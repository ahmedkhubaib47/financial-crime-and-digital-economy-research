"""Questionnaire schema definition for survey-based financial-behavior research.

The schema is the contract between data collection and analysis: every item
declares its type, allowed values, scale membership and whether it is a
direct identifier that must never be published.  The demonstration schema
below is a reconstruction template for the recovery of the original
undergraduate survey instrument; it is not claimed to be the original
questionnaire.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ITEM_TYPES = ("likert5", "binary", "categorical", "numeric", "identifier")


@dataclass(frozen=True)
class SurveyItem:
    name: str
    prompt: str
    item_type: str
    scale: str | None = None          # Likert scale membership, if any
    categories: tuple = ()            # allowed values for categorical items
    reverse_coded: bool = False       # reverse before scale scoring
    identifier: bool = False          # direct identifier: never publish

    def __post_init__(self):
        if self.item_type not in ITEM_TYPES:
            raise ValueError(f"Unknown item type: {self.item_type}")
        if self.item_type == "categorical" and not self.categories:
            raise ValueError(f"Categorical item {self.name} needs categories")


@dataclass(frozen=True)
class Questionnaire:
    title: str
    items: tuple[SurveyItem, ...] = field(default_factory=tuple)

    @property
    def item_names(self) -> list[str]:
        return [item.name for item in self.items]

    @property
    def identifier_columns(self) -> list[str]:
        return [item.name for item in self.items if item.identifier]

    def scale_items(self, scale: str) -> list[SurveyItem]:
        return [item for item in self.items if item.scale == scale]

    @property
    def scales(self) -> list[str]:
        return sorted({item.scale for item in self.items if item.scale})


def demonstration_questionnaire() -> Questionnaire:
    """Template instrument: digital-finance exposure and scam vulnerability."""
    likert = lambda name, prompt, scale, rev=False: SurveyItem(  # noqa: E731
        name=name, prompt=prompt, item_type="likert5", scale=scale,
        reverse_coded=rev,
    )
    items = (
        SurveyItem("respondent_ref", "Internal respondent reference",
                   "identifier", identifier=True),
        SurveyItem("age_band", "Age band", "categorical",
                   categories=("18-24", "25-34", "35-44", "45-54", "55+")),
        SurveyItem("education", "Highest completed education", "categorical",
                   categories=("secondary", "bachelor", "master", "other")),
        SurveyItem("uses_mobile_banking", "Uses mobile banking", "binary"),
        SurveyItem("holds_crypto", "Holds cryptocurrency", "binary"),
        SurveyItem("experienced_scam_attempt",
                   "Has received a suspected scam message or call", "binary"),
        SurveyItem("lost_money_to_scam",
                   "Has lost money to an online scam", "binary"),
        # Digital financial literacy scale (1 = strongly disagree ... 5 = agree)
        likert("dfl_verify_sender",
               "I verify the sender before acting on financial messages",
               "digital_financial_literacy"),
        likert("dfl_otp_sharing",
               "Sharing a one-time passcode with a caller is safe",
               "digital_financial_literacy", rev=True),
        likert("dfl_url_check",
               "I check website addresses before entering banking details",
               "digital_financial_literacy"),
        likert("dfl_2fa",
               "I use two-factor authentication on financial accounts",
               "digital_financial_literacy"),
        # Trust in digital finance scale
        likert("trust_banks_digital",
               "I trust banks' digital channels with my money",
               "trust_digital_finance"),
        likert("trust_crypto_platforms",
               "I trust cryptocurrency platforms with my money",
               "trust_digital_finance"),
        likert("trust_cash_safer",
               "Cash is safer than digital payments",
               "trust_digital_finance", rev=True),
        likert("trust_regulation",
               "Regulation adequately protects digital-finance users",
               "trust_digital_finance"),
    )
    return Questionnaire(
        title="Digital finance exposure and scam vulnerability (template)",
        items=items,
    )
