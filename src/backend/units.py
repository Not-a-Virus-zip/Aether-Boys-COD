from __future__ import annotations
import pint
from dataclasses import dataclass, field
from ..database.database_logic import MeasureTypeQuery as mtq
from . import existing

unit_reg: pint.UnitRegistry = pint.UnitRegistry()

# NOTE: quantity must be positive, we don't support -3 apples here.
def interpret_quantity(quantity_expression: str, unit_constraint: pint.Unit | None = None) -> pint.Quantity:
    quantity_expression = quantity_expression.strip()
    if not quantity_expression:
        raise ValueError("no quantity provided")
    quantity = unit_reg.parse_expression(quantity_expression)

    if unit_constraint is not None:
        base_unit = quantity.units
        if (unit_constraint != quantity.units and quantity.unitless):
            # try to multiply by the unit constraint
            try:
                quantity *= unit_constraint
            except pint.PintError:
                pass
        # TODO: Validate against list of supported units
        if not quantity.is_compatible_with(unit_constraint):
            raise ValueError(f"Incompatible units: {base_unit} and {unit_constraint}")
    
    if quantity.m < 0:
        raise ValueError("quantity cannot be negative")
    return quantity


def get_units(unit_name: str) -> pint.Unit:
    try:
        return getattr(unit_reg, unit_name)
    except pint.UndefinedUnitError:
        return unit_reg.dimensionless
        # units.define(f"{unit_name} = ")

@dataclass(frozen=True)
class MeasureType:
    id: int
    name: str
    
    # Note: this field gets computed by __post_init__. You don't need to pass in a value for it.
    pint_unit: pint.Unit = field(init=False, compare=False)

    def __post_init__(self):
        # have to use this to initialize a value on a frozen object
        object.__setattr__(self, "pint_unit", getattr(unit_reg, self.name))

        existing.type_check_self(self)


class MeasureTypeList:
    def load_measure_type_list(self):
        """Search for existing ingredient tags"""
        mt_list = []
        for measure in mtq.run_select():
            mt_list.append(MeasureType(measure[0], measure[1]))
        return mt_list