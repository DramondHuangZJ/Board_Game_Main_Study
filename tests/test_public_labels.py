import io, zipfile, json
from urllib.parse import parse_qs, urlsplit
import pandas as pd
import pytest
from pilot.storage import Store, ORDERS
from pilot.labels import LABELS, public
from pilot.content import questionnaire_url
from pilot.analysis import report, export_zip, merge_external

def test_public(tmp_path):
    db=Store(tmp_path/"test.db")
    for order in ORDERS:
        for game in order:
            qs=parse_qs(urlsplit(questionnaire_url("https://survey.example/","P",game,1,order,"en","https://example.org/")).query)
            assert qs["game_id"]==[LABELS[game]]
            assert qs["assigned_order"]==[public(",".join(order))]
    data=pd.DataFrame([["P",k] for k in LABELS]+[["P","Chinese game"]],columns=["participant_id","game_id"])
    path=tmp_path/"survey.csv"
    data.to_csv(path,index=False)
    with pytest.raises(ValueError,match="Duplicate"): merge_external(db,path,True)
    assert public({"game":ORDERS[0][1]})=={"game":"Portuguese game"}
    db.start('en',True,ORDERS[0])
    bundle=zipfile.ZipFile(io.BytesIO(export_zip(db,True,False)))
    output=b"".join(bundle.read(n) for n in bundle.namelist())+json.dumps(report(db,True)).encode()
    for old,label in LABELS.items():
        assert label.encode() in output
        assert old.encode() not in output.lower()
