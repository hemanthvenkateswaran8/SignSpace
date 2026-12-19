"""Template for a verified sentence-level translator.

Rename to `translator_adapter.py` only after implementing a real model.
This file intentionally raises NotImplementedError so the system cannot
pretend that translation is available.
"""


class Translator:
    def __init__(self, **kwargs) -> None:
        # Load your verified seq2seq checkpoint here.
        self.kwargs = kwargs

    def translate(self, tokens: list[str], language: str) -> str:
        raise NotImplementedError(
            "Implement sentence-level translation with a verified model before use"
        )
