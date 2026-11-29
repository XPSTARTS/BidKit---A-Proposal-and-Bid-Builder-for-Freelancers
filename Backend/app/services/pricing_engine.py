from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from app.core.exceptions import ValidationError
from app.models.proposal import PricingType


@dataclass(frozen=True)
class LineItemInput:
    description: str
    quantity: Decimal
    unit_price: Decimal


@dataclass(frozen=True)
class PricingBreakdown:
    pricing_type: str
    subtotal: Decimal
    discount: Decimal
    taxable_amount: Decimal
    tax_rate: Decimal
    tax_amount: Decimal
    total: Decimal


class PricingStrategy(ABC):
    @staticmethod
    def round_currency(value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _finalize(
        self,
        pricing_type: str,
        raw_subtotal: Decimal,
        tax_rate: Decimal,
        discount: Decimal,
    ) -> PricingBreakdown:
        subtotal = self.round_currency(raw_subtotal)
        clean_discount = self.round_currency(discount)
        clean_tax_rate = self.round_currency(tax_rate)

        if clean_discount < Decimal("0.00"):
            raise ValidationError("Discount cannot be negative.")
        if clean_discount > subtotal:
            raise ValidationError(
                "Discount cannot exceed the proposal subtotal.",
                details={"subtotal": str(subtotal), "discount": str(clean_discount)},
            )
        if clean_tax_rate < Decimal("0.00") or clean_tax_rate > Decimal("100.00"):
            raise ValidationError("Tax rate must be between 0% and 100%.")

        taxable_amount = self.round_currency(subtotal - clean_discount)
        tax_amount = self.round_currency(taxable_amount * (clean_tax_rate / Decimal("100")))
        total = self.round_currency(taxable_amount + tax_amount)

        return PricingBreakdown(
            pricing_type=pricing_type,
            subtotal=subtotal,
            discount=clean_discount,
            taxable_amount=taxable_amount,
            tax_rate=clean_tax_rate,
            tax_amount=tax_amount,
            total=total,
        )

    @abstractmethod
    def calculate(
        self,
        items: list[LineItemInput],
        tax_rate: Decimal,
        discount: Decimal,
    ) -> PricingBreakdown:
        raise NotImplementedError


class FixedPricingStrategy(PricingStrategy):
    def calculate(
        self,
        items: list[LineItemInput],
        tax_rate: Decimal,
        discount: Decimal,
    ) -> PricingBreakdown:
        if not items:
            raise ValidationError("A proposal requires at least one deliverable line item.")

        raw_subtotal = Decimal("0.00")
        for item in items:
            if item.quantity <= Decimal("0"):
                raise ValidationError(f"Quantity must be greater than 0 for '{item.description}'.")
            if item.unit_price < Decimal("0"):
                raise ValidationError(f"Unit price cannot be negative for '{item.description}'.")
            raw_subtotal += item.quantity * item.unit_price

        return self._finalize(PricingType.FIXED.value, raw_subtotal, tax_rate, discount)


class HourlyPricingStrategy(PricingStrategy):
    def calculate(
        self,
        items: list[LineItemInput],
        tax_rate: Decimal,
        discount: Decimal,
    ) -> PricingBreakdown:
        if not items:
            raise ValidationError("An hourly proposal requires at least one estimated work block.")

        raw_subtotal = Decimal("0.00")
        for item in items:
            if item.quantity <= Decimal("0"):
                raise ValidationError(f"Estimated hours must be greater than 0 for '{item.description}'.")
            if item.unit_price < Decimal("0"):
                raise ValidationError(f"Hourly rate cannot be negative for '{item.description}'.")
            raw_subtotal += item.quantity * item.unit_price

        return self._finalize(PricingType.HOURLY.value, raw_subtotal, tax_rate, discount)


class PricingEngine:
    _STRATEGIES: dict[str, PricingStrategy] = {
        PricingType.FIXED.value: FixedPricingStrategy(),
        PricingType.HOURLY.value: HourlyPricingStrategy(),
    }

    @classmethod
    def compute(
        cls,
        pricing_type: str,
        items: list[LineItemInput],
        tax_rate: Decimal = Decimal("0.00"),
        discount: Decimal = Decimal("0.00"),
    ) -> PricingBreakdown:
        strategy = cls._STRATEGIES.get(pricing_type)
        if not strategy:
            raise ValidationError(f"Unsupported pricing type '{pricing_type}'. Use 'fixed' or 'hourly'.")
        return strategy.calculate(items, tax_rate, discount)