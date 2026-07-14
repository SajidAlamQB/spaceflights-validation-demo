"""Contracts for the ``companies`` dataset family."""

import pandera.pandas as pa


class RawCompaniesSchema(pa.DataFrameModel):
    """Contract on the RAW supplier file — validated on load.

    Raw ``company_rating`` is a percentage string like ``"100%"`` and
    ``iata_approved`` is ``t``/``f``; the contract pins exactly that shape,
    so a supplier format change fails at the I/O boundary, before any node.
    """

    id: int = pa.Field(nullable=False, unique=True)
    company_rating: str = pa.Field(nullable=True, str_matches=r"^\d+%$")
    iata_approved: str = pa.Field(nullable=True, isin=["t", "f"])

    class Config:
        strict = False  # extra columns allowed
        coerce = True


class PreprocessedCompaniesSchema(pa.DataFrameModel):
    """Contract on the PREPROCESSED output — validated on save.

    After preprocessing, ``company_rating`` must be a float in [0, 1] and
    ``iata_approved`` a boolean. If the node produces anything else, the
    write never happens.
    """

    id: int = pa.Field(nullable=False, unique=True)
    company_rating: float = pa.Field(ge=0, le=1, nullable=True)
    iata_approved: bool = pa.Field(nullable=True)

    class Config:
        strict = False
        coerce = True
