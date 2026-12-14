"""Select the Slack reply check or the due twice-daily price audit. No remote calls."""
import argparse,datetime,json
from pathlib import Path
from zoneinfo import ZoneInfo
ROOT=Path(__file__).resolve().parents[1]
NZ=ZoneInfo('Pacific/Auckland')

def latest_price_slot(now):
    if now.tzinfo is None:
        raise ValueError('Explicit timezone required')
    local=now.astimezone(NZ)
    slots=[datetime.datetime.combine(local.date()-datetime.timedelta(days=d),datetime.time(h,30),NZ)
           for d in range(2) for h in (2,14)]
    return max(s for s in slots if s<=local)

def select_mode(now,state):
    slot=latest_price_slot(now)
    completed=state.get('last_completed_slot')
    completed=datetime.datetime.fromisoformat(completed) if completed else None
    due=completed is None or completed<slot
    return {'run_kind':'price_maintenance_and_slack_replies' if due else 'slack_reply_check',
            'price_audit_due':due,'latest_due_price_slot':slot.isoformat(),
            'checked_at':now.isoformat(),'timezone':'Pacific/Auckland',
            'reply_polling':'every 30 minutes on the hour and half-hour'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--now');p.add_argument('--mark-price-audit-complete',action='store_true');p.add_argument('--run-id');a=p.parse_args()
    now=datetime.datetime.fromisoformat(a.now.replace('Z','+00:00')) if a.now else datetime.datetime.now(datetime.timezone.utc)
    state_path=ROOT/'price-run-state.json';state=json.loads(state_path.read_text()) if state_path.exists() else {}
    result=select_mode(now,state)
    if a.mark_price_audit_complete:
        if not a.run_id:p.error('--run-id required when marking a completed full audit')
        state.update(last_completed_slot=result['latest_due_price_slot'],last_full_price_run_id=a.run_id,last_full_price_completed_at=now.isoformat())
        state_path.write_text(json.dumps(state,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main()
