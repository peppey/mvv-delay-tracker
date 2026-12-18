import pandas as pd

from mvv_delay_tracker.analysis.plotting import (
    calculate_average_station_delay,
    calculate_punctuality_by_transport_mode,
    calculate_transport_mode_delays,
    classify_transport_mode,
    create_delay_comparison_plot,
    create_delay_distribution_plot,
    create_delay_heatmap,
    create_punctuality_plot,
    filter_munich_lines,
    filter_munich_stops,
)


def test_classify_transport_mode():
    assert classify_transport_mode("S1") == "S-Bahn"
    assert classify_transport_mode("S20") == "S-Bahn"
    assert classify_transport_mode("U1") == "U-Bahn"
    assert classify_transport_mode("U12") == "U-Bahn"
    assert classify_transport_mode("18") == "Tram/Bus"
    assert classify_transport_mode("X30") == "Tram/Bus"
    assert classify_transport_mode("N40") == "Tram/Bus"
    assert classify_transport_mode("RE1") is None


def test_calculate_transport_mode_delays():
    delay_df = pd.DataFrame({
        "line": ["S1", "U12", "18", "X30"],
        "departure_delay": [60, 120, 180, 240],
    })

    result = calculate_transport_mode_delays(delay_df)

    assert list(result["transport_mode"]) == [
        "S-Bahn",
        "U-Bahn",
        "Tram",
        "Bus",
    ]
    assert list(result["delay_minutes"].iloc[:3]) == [1.0, 2.0, 3.0]
    assert pd.isna(result.loc[3, "delay_minutes"])


def test_filter_munich_lines(tmp_path):
    lines_path = tmp_path / "munich_lines.csv"
    lines_path.write_text(
        "line,mode\nS6,S-Bahn\nU3,U-Bahn\n18,Tram\n"
    )
    delay_df = pd.DataFrame({
        "line": ["S6", "U3", "18", "SEV S6", "RE1"],
        "departure_delay": [60, 120, 180, 240, 300],
    })

    result = filter_munich_lines(delay_df, str(lines_path))

    assert list(result["line"]) == ["S6", "U3", "18"]



def test_filter_munich_stops_keeps_only_listed_stop_names(tmp_path):
    stops_path = tmp_path / "munich_stops.csv"
    stops_path.write_text("stop_id,stop_name\na1,Marienplatz\na2,Ostbahnhof\n")
    delay_df = pd.DataFrame({
        "stop_id": ["x", "y", "z"],
        "stop_name": ["Marienplatz", "Mammendorf", "Ostbahnhof"],
        "departure_delay": [60, 600, 120],
    })

    result = filter_munich_stops(delay_df, str(stops_path))

    assert list(result["stop_name"]) == ["Marienplatz", "Ostbahnhof"]


def test_calculate_average_station_delay_clips_before_averaging():
    delay_df = pd.DataFrame({
        "stop_name": ["Marienplatz", "Marienplatz"],
        "departure_delay": [-600, 240],
    })

    result = calculate_average_station_delay(delay_df)

    assert result.loc[0, "delay_minutes"] == 2.0

def test_create_delay_comparison_plot(tmp_path):
    delay_df = pd.DataFrame({
        "line": ["S1", "U12", "18"],
        "departure_delay": [60, 120, 180],
    })
    output_path = tmp_path / "delay_comparison.png"

    create_delay_comparison_plot(delay_df, str(output_path))

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_create_delay_distribution_plot(tmp_path):
    delay_df = pd.DataFrame({
        "line": ["S1", "S1", "U1", "18", "18"],
        "departure_delay": [60, 180, 120, 60, 240],
    })
    output_path = tmp_path / "delay_distribution.png"

    create_delay_distribution_plot(delay_df, str(output_path))

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_calculate_punctuality_uses_six_minute_threshold(tmp_path):
    lines_path = tmp_path / "munich_lines.csv"
    lines_path.write_text("line,mode\nS1,S-Bahn\nU1,U-Bahn\n")
    delay_df = pd.DataFrame({
        "line": ["S1", "S1", "S1", "S1", "U1"],
        "departure_delay": [-120, 359, 360, 600, None],
    })

    result = calculate_punctuality_by_transport_mode(
        delay_df, lines_path=str(lines_path)
    ).set_index("transport_mode")

    assert result.loc["S-Bahn", "punctual_percent"] == 50.0
    assert result.loc["S-Bahn", "unpunctual_percent"] == 50.0
    assert result.loc["S-Bahn", "number_of_observations"] == 4
    assert pd.isna(result.loc["U-Bahn", "punctual_percent"])


def test_create_punctuality_plot(tmp_path):
    delay_df = pd.DataFrame({
        "line": ["S1", "U1", "18", "X30"],
        "departure_delay": [60, 400, 120, 900],
    })
    output_path = tmp_path / "punctuality.png"

    create_punctuality_plot(delay_df, str(output_path))

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_create_delay_heatmap(tmp_path):
    delay_df = pd.DataFrame({
        "observation_timestamp": [
            "2026-09-07 08:00:00",
            "2026-09-08 17:00:00",
        ],
        "departure_delay": [60, 180],
    })
    output_path = tmp_path / "delay_heatmap.png"

    create_delay_heatmap(delay_df, str(output_path))

    assert output_path.exists()
    assert output_path.stat().st_size > 0
