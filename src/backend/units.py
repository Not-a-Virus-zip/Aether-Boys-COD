from __future__ import annotations
import itertools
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

def to_measure_type(measure_type_from_database: tuple):
    measureID, name, abbrev, dimension = measure_type_from_database
    return MeasureType(int(measureID), str(name))

class MeasureTypeBackend:
    all_dimensions: list[str]
    valid_units: list[MeasureType]

    def __init__(self) -> None:
        self.all_dimensions = mtq.get_all_dimensions()
        self.valid_units = order_units_sensibly(list(map(to_measure_type, mtq.run_select())))

    def get_dimension(self, measure_name: str) -> tuple[MeasureType,...]:
        return tuple(
            MeasureType(mt_id, mt_name) for mt_name, mt_id 
            in mtq.get_dimension(measure_name)
        )

    def same_dimension(self, base_name: str, target_name: str) -> bool:
        if mtq.get_dimension(base_name) == mtq.get_dimension(target_name):
            return True
        else:
            return False

def order_units_sensibly(input_units: list[MeasureType]) -> list[MeasureType]:
    def sortable_dimensionality(mt: MeasureType) -> tuple[tuple[str, int], ...]:
        return tuple(sorted((a, int(b.real)) for a, b in mt.pint_unit.dimensionality.items()))
    
    def system_key(mt: MeasureType)-> tuple[tuple[tuple[str, int], ...], tuple[str, ...]]:
        sample_qty = 1 * mt.pint_unit
        return (
            sortable_dimensionality(mt), # Should ensure (more or less) that units in the same group are compatible
            tuple(sorted(map(str, sample_qty.to_unprefixed().u.systems))),
        )
    
    sorted_by_system = sorted(input_units, key=system_key)
    units_sorted_by_system = (
        sorted(
        ((system, list(mts)) for system, mts in 
            itertools.groupby(
            sorted_by_system,
            key=system_key)
        ),
        key=lambda t: t[0])
    )
    
    ordered_units = []
    for _, measuretypes in units_sorted_by_system:
        measures = sorted(measuretypes, key=lambda u: 1*u.pint_unit)
        ordered_units.extend(measures)
    
    return ordered_units