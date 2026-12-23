from typing import Annotated

from pydantic import AfterValidator, Field


def remove_null_characters(value: str) -> str:
    return value.replace("\x00", "")


def clean_text(value: str) -> str:
    cleaned = remove_null_characters(value).strip()
    if not cleaned:
        raise ValueError("must not be blank")
    return cleaned


StoredText = Annotated[str, AfterValidator(clean_text)]
Score = Annotated[int, Field(ge=0, le=100)]
