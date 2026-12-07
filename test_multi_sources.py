import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import engine
import gfz_source
import prism
from source_evidence import quake_observation


Q = {
    "tmd-open-seismic": "https://data.tmd.go.th/api/quake",
    "emsc-earthquake": "https://www.seismicportal.eu/event",
    "gfz-earthquake": "https://geofon.gfz.de/eqinfo/event.php",
    "usgs-earthquake": "https://earthquake.usgs.gov/earthquakes/eventpage",
}


def row(i, source, offset=0, lat=19.1):
    stamp = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
    return {"id":i, "sourceId":source, "publisher":source, "url":Q[source]+"?id="+i,
            "title":"Earthquake in Myanmar 4.4",
            "published":(stamp+dt.timedelta(seconds=offset)).isoformat(),
            "magnitude":4.4, "magnitudeType":"mb", "latitude":lat, "longitude":98.4}


class MultiSourceTests(unittest.TestCase):
    def test_same_incident_requires_time_and_place_in_both_algorithms(self):
        rows = [row("a","tmd-open-seismic",-600), row("b","emsc-earthquake",-610),
                row("c","gfz-earthquake",-612), row("d","usgs-earthquake",-606),
                row("far","emsc-earthquake",-602,20), row("later","tmd-open-seismic",-6)]
        expected = {frozenset("abcd"), frozenset(["far"]), frozenset(["later"])}
        def check(events):
            self.assertEqual({frozenset(s["id"] for s in e["sources"]) for e in events}, expected)
            evidence = next(e["evidence"] for e in events if len(e["sources"])==4)
            self.assertEqual((evidence["reportCount"],evidence["reportPublisherCount"]),(4,4))
            self.assertFalse(evidence["independentConfirmation"])
        check(prism.cluster([dict(x) for x in rows]))
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(engine,"DATA",Path(tmp)), mock.patch.object(engine,"CachedEncoder") as enc:
            enc.return_value.encode.side_effect=lambda values: np.ones((len(values),1))
            check(engine.build([dict(x) for x in rows])[0])

    def test_distinct_context_rows_do_not_inflate_coverage(self):
        a=row("a","tmd-open-seismic")
        a.update(sourceId="tmd-open-forecast7-region", title="Forecast", url="https://data.tmd.go.th/daily#region-a")
        b={**a, "id":"b", "url":"https://data.tmd.go.th/daily#region-b"}
        out=prism.cluster([a,b])
        self.assertEqual(len(out),2)
        self.assertTrue(all(e["evidence"]["reportPublisherCount"]==1 for e in out))
        self.assertTrue(all(e["evidence"]["reportedOriginGroups"]==0 for e in out))

    def test_gfz_filters_rows_and_domain_and_accepts_an_empty_window(self):
        source={"id":"gfz-earthquake","publisher":"GFZ","url":"https://geofon.gfz.de/fdsnws/event/1/query",
                "type":"research","license":"CC BY 4.0","licenseUrl":"https://geofon.gfz.de/eqinfo/faq/"}
        now=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(hours=1)).replace(tzinfo=None).isoformat(timespec="seconds")
        valid=f"gfz2026test|{now}|19|98|10|||GFZ||mb|4.2||Myanmar|earthquake"
        data=gfz_source.HEAD+"|EventType\n"+valid.replace("2026test","2026junk").replace("|19|","|bad|")+"\n"+valid
        with mock.patch.object(prism,"bounded_get",return_value=(data.encode(),{})) as get:
            items,status=gfz_source.fetch(source,prism)
            self.assertTrue(status["ok"])
            self.assertEqual(len(items),1)
            self.assertIsNotNone(quake_observation(items[0]))
            self.assertEqual(items[0]["originAgency"],"gfz")
            self.assertEqual(get.call_args.kwargs["attempts"],1)
            self.assertIn("limit=60",get.call_args.args[0])
        with mock.patch.object(prism,"bounded_get",return_value=(b"",{})):
            items,status=gfz_source.fetch(source,prism)
            self.assertEqual(items,[])
            self.assertTrue(status["ok"] and status["empty"])
        with mock.patch.object(prism,"bounded_get") as get:
            _,status=gfz_source.fetch({**source,"url":"https://other.example/fdsnws/event/1/query"},prism)
            self.assertFalse(status["ok"])
            get.assert_not_called()
