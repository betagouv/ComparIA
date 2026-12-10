"""
Server-Sent Events (SSE) streaming support for arena comparisons.

Handles real-time streaming of model responses to the frontend using SSE protocol.
"""

import asyncio
import json
import logging
import traceback
from contextlib import aclosing
from typing import Any, AsyncGenerator, Literal, TypedDict

import litellm
import sentry_sdk
from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

from backend.arena.conversation import (
    AnyMessageRead,
    SystemMessageRead,
    bot_response_async,
)
from backend.arena.services import update_comparison_error, update_comparison_llm_id
from backend.config import CustomModelsSelection, settings
from backend.errors import ChatError, ContextTooLongError, EmptyResponseError
from backend.llms.data import get_llms_data
from backend.llms.models import LLMDataEnabled
from backend.selection_modes.services import pick_replacement_model
from backend.tools.models import ToolSpec
from backend.tools.services import resolve_tools
from utils.database.models import (
    BOT_POS,
    BotPos,
    ComparisonPublic,
    ComparisonRead,
    ErrorCode,
    ErrorDetails,
    LLMMessageCreate,
    TurnPublic,
    TurnRead,
)

logger = logging.getLogger("languia")


def error_code(e: Exception) -> ErrorCode:
    """The one thing about a failure the browser is allowed to be told.

    Provider messages carry base URLs, provider names and model identity, so
    sending them on would tell a voter who they are voting for. `ChatError`
    carries the code in its `message`, which is what reaches the client.
    """
    if isinstance(e, litellm.Timeout):
        return "timeout"
    if isinstance(e, ContextTooLongError):
        return "context_too_long"
    if isinstance(e, EmptyResponseError):
        return "empty_response"
    return "provider_error"


class SSEEventMsgChunk(TypedDict):
    type: Literal["chunk"]
    pos: BotPos
    # `LLMMessageCreate` as JSON, without `agent_trace` when it has not changed
    # since the previous chunk. See `chunk_message`.
    llm_msg: dict[str, Any]


class SSEEventMsgComplete(TypedDict):
    type: Literal["complete"]
    pos: BotPos


class SSEEventMsgError(TypedDict):
    type: Literal["error"]
    pos: BotPos
    error: ErrorCode


class SSEEventInit(TypedDict):
    type: Literal["init"]
    comparison: ComparisonPublic


class SSEEventSwap(TypedDict):
    type: Literal["swap"]
    pos: BotPos


class SSEEventTurn(TypedDict):
    type: Literal["add", "update"]
    turn: TurnPublic


class SSEEventComplete(TypedDict):
    type: Literal["complete"]


class SSEEventError(TypedDict):
    type: Literal["error"]
    error: ErrorCode


class SSEEventWarning(TypedDict):
    """Only event of the stream when a check asks the user to confirm."""

    type: Literal["warning"]
    warnings: list[dict[str, str]]
    warning_token: str


AnySSEEventMsg = SSEEventMsgChunk | SSEEventMsgComplete | SSEEventMsgError
AnySSEEvent = (
    AnySSEEventMsg
    | SSEEventInit
    | SSEEventTurn
    | SSEEventSwap
    | SSEEventComplete
    | SSEEventError
    | SSEEventWarning
)


def format_sse_event(data: AnySSEEvent) -> str:
    """
    Format event for sse streaming with fastapi json encoder.
    """
    return f"data: {json.dumps(jsonable_encoder(data))}\n\n"


def chunk_message(llm_msg: LLMMessageCreate, send_trace: bool) -> dict[str, Any]:
    """What one chunk tells the browser about a message being written.

    A chunk goes out every few words, and resending every tool step and result
    with each one streamed megabytes for a short tool-using answer. Steps are
    only ever appended, so the trace goes out only when a step was added, and
    the browser keeps the last one it got otherwise.

    A tool result's raw `content` is left out when its sources say the same
    thing, which is what the arena shows in that case; the saved message keeps
    both.
    """
    data = llm_msg.model_dump(
        mode="json",
        exclude=(None if send_trace else {"agent_trace"}),
    )
    for event in data.get("agent_trace") or []:
        if event["type"] == "tool_result" and any(
            source.get("content") or source.get("name") for source in event["results"]
        ):
            event["content"] = ""
    return data


async def stream_llm_response(
    pos: BotPos,
    llm: LLMDataEnabled,
    turn: TurnRead,
    turn_index: int,
    messages: list[AnyMessageRead],
    request: Request | None = None,
    tools: list["ToolSpec"] | None = None,
) -> AsyncGenerator[AnySSEEventMsg]:
    """
    Stream a single LLM response using Server-Sent Events format.

    Args:
        pos: Which LLM position ("a" or "b")
        llm: LLM data
        turn: Current Turn
        turn_index: Current Turn index
        messages: List of messages to be serialized for llm call
        request: FastAPI Request object for logging

    Yields:
        AnySSEEventMsg
    """

    # A system with its own retrieval is never handed the arena's tools, on any
    # turn, retry or swap: every path that streams a model comes through here.
    # The model it faces keeps them.
    if not llm.arena_tools:
        tools = None

    try:
        # Stream responses from bot_response_async generator
        async with aclosing(
            bot_response_async(
                pos, llm, turn, turn_index, messages, request, tools=tools
            )
        ) as llm_msgs:
            sent_steps: int | None = None
            async for llm_msg in llm_msgs:
                steps = len(llm_msg.agent_trace or [])
                send_trace = steps != sent_steps
                sent_steps = steps
                yield {
                    "type": "chunk",
                    "pos": pos,
                    "llm_msg": chunk_message(llm_msg, send_trace),
                }

        yield {"type": "complete", "pos": pos}

        # The answer itself is kept out: it is quoted back from the prompt often
        # enough to carry whatever the user put in it.
        logger.info(
            f"response_modele_{pos} ({llm.id}): {len(llm_msg.content or '')} chars",
            extra={"request": request},
        )

    except Exception as e:
        error_message = str(e)

        if settings.SENTRY_DSN:
            # Error is silenced to be sent thru sse message, send it to sentry manually
            with sentry_sdk.new_scope() as scope:
                scope.set_tag("llm", llm.human_id)
                sentry_sdk.capture_exception(e)

        error_reason = (
            f"error_during_convo: {llm.id}, {llm.endpoint.api_type}, {error_message}"
        )

        logger.exception(
            error_reason,
            extra={
                "request": request,
                "error": error_message,
                "stacktrace": traceback.format_exc(),
            },
            exc_info=True,
        )

        # The raw message stops here, in the log and in Sentry above.
        raise ChatError(
            message=error_code(e), pos=pos, is_timeout=isinstance(e, litellm.Timeout)
        )


async def stream_comparison_messages(
    comparison: ComparisonRead,
    turn: TurnRead,
    request: Any | None = None,
) -> AsyncGenerator[AnySSEEvent]:
    """
    Stream both LLMs responses in parallel using Server-Sent Events.

    This function orchestrates streaming from both LLMs simultaneously,
    yielding updates as they arrive from either model.

    Args:
        comparison: current Comparison
        turn: current Turn
        request: FastAPI Request object for logging

    Yields:
        AnySSEEvent
    """
    turn_index = len(comparison.turns) - 1
    llms_data = (await get_llms_data()).enabled
    # Resolved once for the turn: both models are offered exactly the same set,
    # and a configured tool is looked up once rather than once per model.
    tools = await resolve_tools(comparison.enabled_tools)

    try:
        # Create async generators for both models
        generators: dict[BotPos, AsyncGenerator[AnySSEEventMsg]] = {
            pos: stream_llm_response(
                pos,
                llms_data[getattr(comparison, f"llm_id_{pos}")],
                turn,
                turn_index,
                _get_messages(comparison, pos),
                request,
                tools,
            )
            for pos in BOT_POS
        }
        # Track state from both generators
        complete: dict[BotPos, bool] = {"a": False, "b": False}
        # Track timeout swap attempts (max one per position)
        retried: dict[BotPos, bool] = {"a": False, "b": False}
        # The read in flight for each model. It is kept until it lands rather
        # than cancelled when the other model answers first: cancelling it
        # would end that model's stream mid-answer.
        reads: dict[BotPos, asyncio.Task[AnySSEEventMsg]] = {}

        try:
            # Consume both generators in parallel
            while not (complete["a"] and complete["b"]):
                for pos in BOT_POS:
                    if not complete[pos] and pos not in reads:
                        reads[pos] = asyncio.create_task(anext(generators[pos]))

                if not reads:
                    break

                # Wait for next chunk from either model
                await asyncio.wait(reads.values(), return_when=asyncio.FIRST_COMPLETED)

                # Process completed chunks
                for pos in [
                    pos for pos in BOT_POS if pos in reads and reads[pos].done()
                ]:
                    task = reads.pop(pos)
                    try:
                        event = task.result()
                    except ChatError as e:
                        # On first-turn timeout, swap the model if it wasn't user-selected
                        failing_llm_id = getattr(comparison, f"llm_id_{e.pos}")
                        if (
                            e.is_timeout
                            and turn_index == 0
                            and not retried[e.pos]
                            and not _is_model_user_selected(
                                failing_llm_id, comparison.custom_models_selection
                            )
                        ):
                            if new_llm_id := await pick_replacement_model(
                                comparison, e.pos, charged=True
                            ):
                                await update_comparison_llm_id(
                                    comparison, e.pos, new_llm_id
                                )
                                logger.warning(
                                    f"LLM '{failing_llm_id}' timed out, swapping to '{new_llm_id}'"
                                )
                                generators[e.pos] = stream_llm_response(
                                    e.pos,
                                    llms_data[new_llm_id],
                                    turn,
                                    turn_index,
                                    _get_messages(comparison, e.pos),
                                    request,
                                    tools,
                                )
                                retried[e.pos] = True
                                yield {"type": "swap", "pos": e.pos}
                                continue
                            # No replacement available, fall through to raise
                        raise

                    if event["type"] == "complete":
                        complete[event["pos"]] = True

                    yield event
        finally:
            # Whether the turn ended, failed, or the visitor left: stop what
            # is still reading and close both streams, which closes the
            # provider connections behind them.
            await _close_streams(reads, generators)

        # Signal completion
        yield {"type": "complete"}
    except ChatError as e:
        # Specific chat error
        # Error logging is done in `stream_llm_response()`
        code = e.message
        await update_comparison_error(
            comparison,
            ErrorDetails(code=code, message=code, pos=e.pos, is_timeout=e.is_timeout),
        )

        yield {"type": "error", "error": code, "pos": e.pos}
    except Exception as e:
        # General error
        if settings.SENTRY_DSN:
            # Error is silenced to be sent thru sse message, send it to sentry manually
            sentry_sdk.capture_exception(e)

        # str(e) would name the provider, so only the generic code is stored.
        await update_comparison_error(
            comparison, ErrorDetails(code="provider_error", message="provider_error")
        )
        logger.error(
            f"[STREAMING] Error in stream_comparison_messages: {e}", exc_info=True
        )
        yield {"type": "error", "error": "provider_error"}


async def _close_streams(
    reads: dict[BotPos, asyncio.Task[AnySSEEventMsg]],
    generators: dict[BotPos, AsyncGenerator[AnySSEEventMsg]],
) -> None:
    """
    Stop the reads in flight, then close every stream.

    A stream cannot be closed while a read is running in it, so the reads are
    cancelled and awaited first. The work is shielded: a visitor who leaves
    mid-turn cancels this task again, and that must not leave a provider
    connection open.
    """
    for task in reads.values():
        task.cancel()

    async def close() -> None:
        await asyncio.gather(*reads.values(), return_exceptions=True)
        await asyncio.gather(
            *(generator.aclose() for generator in generators.values()),
            return_exceptions=True,
        )

    closing = asyncio.create_task(close())
    # The loop only keeps weak references to tasks; hold this one until done.
    _closing.add(closing)
    closing.add_done_callback(_closing.discard)
    await asyncio.shield(closing)


_closing: set[asyncio.Task[None]] = set()


def _get_messages(comparison: ComparisonRead, pos: BotPos) -> list[AnyMessageRead]:
    messages: list[AnyMessageRead] = []

    if system_msg := getattr(comparison, f"system_msg_{pos}"):
        messages.append(SystemMessageRead(content=system_msg))

    for turn in comparison.turns:
        messages.append(turn.user_msg)
        if llm_msg := getattr(turn, f"llm_msg_{pos}"):
            messages.append(llm_msg)

    return messages


def _is_model_user_selected(
    model_name: str, custom_selection: CustomModelsSelection
) -> bool:
    """
    Check if a model was explicitly chosen by the visitor. Only modes that let
    the visitor pick store a selection.
    """
    if not custom_selection:
        return False
    return str(model_name) in custom_selection


class _ClosingStreamingResponse(StreamingResponse):
    """
    A StreamingResponse that always closes its stream when it is done.

    When a visitor stops reading, then hangs up, the cancel lands in `send()`,
    outside the stream, and Starlette leaves the stream suspended until garbage
    collection. Meanwhile the slow model's provider connection stays open and
    the comparison stays marked as streaming.
    """

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            if aclose := getattr(self.body_iterator, "aclose", None):
                await asyncio.shield(asyncio.ensure_future(aclose()))


def create_sse_response(generator: AsyncGenerator[str]) -> StreamingResponse:
    """
    Create a FastAPI StreamingResponse configured for Server-Sent Events.

    Args:
        generator: AsyncGenerator yielding SSE-formatted strings

    Returns:
        StreamingResponse configured with proper SSE headers
    """
    return _ClosingStreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable buffering for Nginx
        },
    )
