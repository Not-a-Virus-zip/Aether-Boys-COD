from __future__ import annotations
from dataclasses import dataclass
from datetime import date

import pint

from . import (
    ingredient_list as il,
    virtual_pantry as vp,
    units as u,
    existing
)
from ..database.database_logic import (
    ShoppingListQuery as shop_query,
    DetailedShopHistoryQuery as dhistory_query,
    SimpleShopHistoryQuery as shistory_query,
)
from ..user_interface import user_interface_impl as ui
from ..update_flags import DataUpdate

# @dataclass(frozen=True)
# class SimpleShopHistory:
#     # trips_taken: ((trip_id, (start_date, end_date), num_items_bought))
#     trips_taken: tuple[tuple[int, tuple[date, date], int], ...]

type SimpleShopHistory = tuple[SimpleTrip, ...]

@dataclass(frozen=True)
class SimpleTrip:
    id: int
    date_span: tuple[date, date]
    num_bought: int

    __post_init__ = existing.type_check_self

@dataclass(frozen=True)
class DetailedShopHistory:
    # ingredients_bought: (ExistingIngredient, qty)
    ingredients_bought: tuple[tuple[il.ExistingIngredient, pint.Quantity], ...]
    
    __post_init__ = existing.type_check_self

class ShopHistoryManager:

    def get_detailed_trip(self, tripID: int) -> DetailedShopHistory:
        """Gives the history of a given trip"""
        results = dhistory_query.run_select(filter_column="trip", filter_value=str(tripID))
        shop_history = []
        for ingid, ingname, ingtag, tripid, ingqty, tripmeasureid, tripunitname in results:
            mt = u.MeasureType(tripmeasureid, tripunitname)
            ingr = il.ExistingIngredient(ingname, ingtag, mt, ingid)
            qty = mt.pint_unit * float(ingqty)
            shop_history.append((ingr, qty))
        return DetailedShopHistory(tuple(shop_history))
    
    def get_simple_trips(self, 
                          start_date: date | None = None,
                          end_date: date | None = None,
                          ) -> SimpleShopHistory:
        """Gives a list of simple shopping list data"""
        if start_date is not None and end_date is not None:
            history = shistory_query.run_select(group_by=True,filter_value=(start_date.isoformat(), end_date.isoformat()), filter_column='date')
        else:
            history = shistory_query.run_select(group_by=True)  # Group by is used to give the number of items bought
        print(f"{history=}")
        return tuple(SimpleTrip(int(id), (date.fromisoformat(start), date.fromisoformat(end)), int(num_bought)) for id, _, start, end, num_bought in history)

def excercise_detailed_shop_history():
    h = ShopHistoryManager()
    for trip in h.get_simple_trips():
        print(h.get_detailed_trip(trip.id))

