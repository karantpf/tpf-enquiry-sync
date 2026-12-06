"""Karan7Dec2026: retain a published lot's asking price until explicitly Sold."""
import math

def unsold_priced_rows(listing):
    rows=[]
    for row in listing.get('stock_rows',[]):
        status=str(row.get('Status') or '').strip().casefold()
        price=row.get('Price')
        # Missing status/price is an exception for reconciliation, never sale proof.
        if status and status!='sold' and isinstance(price,(int,float)) and not isinstance(price,bool) and math.isfinite(price) and price>0:
            rows.append(row)
    return rows
