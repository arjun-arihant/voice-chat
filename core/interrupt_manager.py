import asyncio

class InterruptManager:
    """
    Thread-safe global state manager to handle interrupts.
    When user speech is detected, it signals cancel_event to interrupt LLM/TTS.
    """
    def __init__(self):
        self.cancel_event = asyncio.Event()

    def set_interrupt(self):
        """Signal all running tasks to cancel playback/generation."""
        self.cancel_event.set()

    def clear_interrupt(self):
        """Clear the interrupt signal."""
        self.cancel_event.clear()

    def is_interrupted(self) -> bool:
        """Check if an interrupt has been signaled."""
        return self.cancel_event.is_set()

# Global singleton
interrupt_manager = InterruptManager()
