"""Public labels at all output boundaries. Database identifiers stay stable."""
import re
from .storage_ids import LABELS
FROM_LABEL = {label: key for key, label in LABELS.items()}
_tokens = re.compile("|".join(map(re.escape, LABELS)))
def public(value):
    if isinstance(value, str):
        return _tokens.sub(lambda m: LABELS[m.group()], value)
    if isinstance(value, dict):
        return {public(k): public(v) for k, v in value.items()}
    if isinstance(value, list):
        return [public(v) for v in value]
    return value

def public_frame(df):
    out = df.copy()
    for col in out.columns:
        if col != "participant_id" and out[col].dtype.kind in "OUS":
            out[col] = out[col].map(public)
    return out
