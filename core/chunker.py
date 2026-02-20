import asyncio
import re
from typing import AsyncIterable, AsyncGenerator

from core.interrupt_manager import interrupt_manager

async def smart_chunk_stream(token_stream: AsyncIterable[str], timeout: float = 0.5) -> AsyncGenerator[str, None]:
    """
    Consumes a stream of tokens (e.g. from LLM) and yields complete sentences or chunks
    based on punctuation, newlines, 10 words, or a timeout.
    """
    buffer = ""
    word_count = 0
    
    stream_iterator = token_stream.__aiter__()
    
    while not interrupt_manager.is_interrupted():
        try:
            # Wait for next token with a timeout
            token = await asyncio.wait_for(stream_iterator.__anext__(), timeout=timeout)
            buffer += token
            word_count += len(token.split()) - 1 if token.strip() else 0
            
            # Check conditions to flush the buffer
            has_punctuation = bool(re.search(r'[.?!]\s', buffer)) or bool(re.search(r'[.?!]$', buffer))
            
            if has_punctuation or '\n' in buffer or word_count >= 10:
                cleaned = buffer.strip()
                if cleaned:
                    yield cleaned
                buffer = ""
                word_count = 0
                
        except asyncio.TimeoutError:
            cleaned = buffer.strip()
            if cleaned:
                yield cleaned
            buffer = ""
            word_count = 0
        except StopAsyncIteration:
            cleaned = buffer.strip()
            if cleaned:
                yield cleaned
            break

    if interrupt_manager.is_interrupted():
        # Discard the rest
        return
