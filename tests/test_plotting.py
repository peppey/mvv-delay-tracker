import pandas as pd

from mvv_delay_tracker.analysis.plotting import (
    calculate_average_station_delay,
    calculate_delay_heatmap_values,
    calculate_delay_statistics,
    calculate_punctuality_by_transport_mode,
    calculate_transport_mode_delays,
    classify_transport_mode,
    create_delay_comparison_plot,
    create_delay_distribution_plot,
    create_delay_heatmap,
    create_punctuality_plot,
    filter_from_start_date,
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
        "trip_id": ["trip_1", "trip_2"],
        "start_date": ["20260907", "20260908"],
    })
    output_path = tmp_path / "delay_heatmap.png"

    create_delay_heatmap(delay_df, str(output_path))

    assert output_path.exists()
    assert output_path.stat().st_size > 0


def test_calculate_delay_heatmap_values_uses_median_per_trip():
    # Sunday 02:00: one trip with many delayed stops, two punctual trips.
    delay_df = pd.DataFrame({
        "observation_timestamp": ["2026-10-04 02:10:00"] * 7,
        "departure_delay": [1200, 1200, 1200, 1200, 1200, 60, 120],
        "trip_id": [
            "night_bus", "night_bus", "night_bus", "night_bus",
            "night_bus", "trip_2", "trip_3",
        ],
        "start_date": ["20261003"] * 7,
    })

    heatmap_values, number_of_trips = calculate_delay_heatmap_values(
        delay_df
    )

    assert number_of_trips == 3
    assert heatmap_values.loc[6, 2] == 2.0
    assert heatmap_values.shape == (7, 24)
    assert heatmap_values.drop(index=6).isna().all().all()


def test_filter_from_start_date_drops_earlier_observations():
    delay_df = pd.DataFrame({
        "observation_timestamp": [
            "2026-09-30 21:59:00+00:00",
            "2026-09-30 22:00:00+00:00",
        ],
    })

    result = filter_from_start_date(delay_df, pd.Timestamp("2026-10-01"))

    assert list(result.index) == [1]


def test_delay_statistics_require_minimum_observations_for_top_line_and_station():
    delay_df = pd.DataFrame({
        "line": ["U1"] * 20 + ["X99"] * 5,
        "stop_name": ["Marienplatz"] * 20 + ["Kleinhalt"] * 5,
        "departure_delay": [60] * 20 + [1800] * 5,
        "observation_timestamp": ["2026-10-01 08:00:00"] * 25,
    })

    result = calculate_delay_statistics(delay_df)

    assert result["most_delayed_line"] == "U1"
    assert result["most_delayed_station"] == "Marienplatz"
    assert result["most_delayed_station_observations"] == 20
