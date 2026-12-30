from build_stats import build

def test_totals(tmp_path):
    f = tmp_path / "a.csv"
    f.write_text("ScheduledDay,AppointmentDay,Age,SMS_received,No-show\n2016-05-01T10:00:00Z,2016-05-10T00:00:00Z,30,1,Yes\n2016-05-10T10:00:00Z,2016-05-10T00:00:00Z,70,0,No\n")
    d = build(f)
    assert (d["total"], d["missed"]) == (2, 1)
