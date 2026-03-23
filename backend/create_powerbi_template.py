"""
SonicLens — Power BI Template Builder (.pbit)
=============================================
Creates SonicLens.pbit with 5 dashboard pages:
  1. Collection Overview  — KPI cards, genre donut, artist bar chart
  2. Feature Distributions — tempo, energy, loudness histograms
  3. Genre Comparison      — feature averages per genre
  4. Temporal Trends       — decade-level trend lines
  5. Track Comparison      — full feature table + scatter plot

Usage (from project root, venv activated):
    python -m backend.create_powerbi_template
"""

from __future__ import annotations
import json
import os
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = PROJECT_ROOT / "database"
ACCDB_PATH = str(DB_DIR / "SonicLens.accdb").replace("\\", "\\\\")
PBIT_PATH = str(DB_DIR / "SonicLens.pbit")


# ---------------------------------------------------------------------------
# Helper: indent a list of M-query lines into a single-line JSON array
# ---------------------------------------------------------------------------

def _m(lines: list[str]) -> list[str]:
    return lines


# ---------------------------------------------------------------------------
# 1. DataModelSchema — Tabular Model definition
# ---------------------------------------------------------------------------

def build_data_model_schema() -> str:
    model = {
        "name": "Model",
        "compatibilityLevel": 1550,
        "model": {
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-US",
            "tables": [
                _table_tracks(),
                _table_audio_features(),
                _table_genres(),
                _table_artists(),
                _table_track_genres(),
                _table_date(),
            ],
            "relationships": _relationships(),
            "expressions": [_expression_db_path()],
            "annotations": [
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
                {"name": "PBIDesktopVersion", "value": "2.136.0"},
            ],
        },
    }
    return json.dumps(model, ensure_ascii=False, indent=2)


# ---- M query expressions ----

def _m_tracks():
    return [
        "let",
        "    Source = Access.Database(db_path, [CreateNavigationProperties=false]),",
        "    tracks_raw = Source{[Schema=\"\",Item=\"tracks\"]}[Data],",
        "    artists_raw = Source{[Schema=\"\",Item=\"artists\"]}[Data],",
        "    albums_raw = Source{[Schema=\"\",Item=\"albums\"]}[Data],",
        "    joined1 = Table.NestedJoin(tracks_raw, {\"artist_id\"}, artists_raw, {\"id\"}, \"ArtistData\", JoinKind.LeftOuter),",
        "    exp1 = Table.ExpandTableColumn(joined1, \"ArtistData\", {\"name\", \"country\"}, {\"artist_name\", \"artist_country\"}),",
        "    joined2 = Table.NestedJoin(exp1, {\"album_id\"}, albums_raw, {\"id\"}, \"AlbumData\", JoinKind.LeftOuter),",
        "    exp2 = Table.ExpandTableColumn(joined2, \"AlbumData\", {\"title\"}, {\"album_title\"}),",
        "    renamed = Table.RenameColumns(exp2, {{\"title\", \"track_title\"}}),",
        "    typed = Table.TransformColumnTypes(renamed, {",
        "        {\"id\", Int64.Type}, {\"artist_id\", Int64.Type}, {\"album_id\", Int64.Type},",
        "        {\"duration_seconds\", type number}, {\"release_year\", Int64.Type},",
        "        {\"is_analyzed\", type logical}, {\"track_title\", type text},",
        "        {\"artist_name\", type text}, {\"album_title\", type text}",
        "    })",
        "in",
        "    typed",
    ]


def _m_audio_features():
    return [
        "let",
        "    Source = Access.Database(db_path, [CreateNavigationProperties=false]),",
        "    af = Source{[Schema=\"\",Item=\"audio_features\"]}[Data],",
        "    typed = Table.TransformColumnTypes(af, {",
        "        {\"id\", Int64.Type}, {\"track_id\", Int64.Type},",
        "        {\"tempo\", type number}, {\"beat_strength\", type number},",
        "        {\"tempo_stability\", type number}, {\"key_num\", Int64.Type},",
        "        {\"mode\", Int64.Type}, {\"key_confidence\", type number},",
        "        {\"loudness_mean\", type number}, {\"loudness_std\", type number},",
        "        {\"dynamic_range\", type number}, {\"brightness\", type number},",
        "        {\"warmth\", type number}, {\"energy\", type number},",
        "        {\"zero_crossing_rate\", type number}",
        "    })",
        "in",
        "    typed",
    ]


def _m_genres():
    return [
        "let",
        "    Source = Access.Database(db_path, [CreateNavigationProperties=false]),",
        "    genres = Source{[Schema=\"\",Item=\"genres\"]}[Data],",
        "    typed = Table.TransformColumnTypes(genres, {",
        "        {\"id\", Int64.Type}, {\"name\", type text}",
        "    })",
        "in",
        "    typed",
    ]


def _m_artists():
    return [
        "let",
        "    Source = Access.Database(db_path, [CreateNavigationProperties=false]),",
        "    artists = Source{[Schema=\"\",Item=\"artists\"]}[Data],",
        "    typed = Table.TransformColumnTypes(artists, {",
        "        {\"id\", Int64.Type}, {\"name\", type text}, {\"country\", type text}",
        "    })",
        "in",
        "    typed",
    ]


def _m_track_genres():
    return [
        "let",
        "    Source = Access.Database(db_path, [CreateNavigationProperties=false]),",
        "    tg = Source{[Schema=\"\",Item=\"track_genres\"]}[Data],",
        "    typed = Table.TransformColumnTypes(tg, {",
        "        {\"track_id\", Int64.Type}, {\"genre_id\", Int64.Type}",
        "    })",
        "in",
        "    typed",
    ]


def _m_date():
    return [
        "let",
        "    StartYear = 1950,",
        "    EndYear = 2030,",
        "    YearList = List.Numbers(StartYear, EndYear - StartYear + 1),",
        "    DecadeList = List.Transform(YearList, each Number.IntegerDivide(_, 10) * 10),",
        "    tbl = Table.FromColumns({YearList, DecadeList}, {\"Year\", \"Decade\"}),",
        "    typed = Table.TransformColumnTypes(tbl, {{\"Year\", Int64.Type}, {\"Decade\", Int64.Type}})",
        "in",
        "    typed",
    ]


# ---- Column definitions ----

def _col(name, dtype, fmt=None, hidden=False, display=None):
    c = {
        "name": name,
        "dataType": dtype,
        "sourceColumn": name,
        "summarizeBy": "none",
    }
    if fmt:
        c["formatString"] = fmt
    if hidden:
        c["isHidden"] = True
    if display:
        c["displayFolder"] = display
    return c


def _measure(name, expr, fmt=None, display=None):
    m = {"name": name, "expression": expr}
    if fmt:
        m["formatString"] = fmt
    if display:
        m["displayFolder"] = display
    return m


# ---- Table definitions ----

def _table_tracks():
    return {
        "name": "Tracks",
        "columns": [
            _col("id", "int64", hidden=True),
            _col("track_title", "string"),
            _col("artist_id", "int64", hidden=True),
            _col("album_id", "int64", hidden=True),
            _col("artist_name", "string"),
            _col("album_title", "string"),
            _col("artist_country", "string"),
            _col("duration_seconds", "double", "0.00"),
            _col("release_year", "int64"),
            _col("is_analyzed", "boolean"),
            _col("file_path", "string", hidden=True),
        ],
        "measures": [
            _measure("Track Count", "COUNTROWS(Tracks)", "#,0"),
            _measure("Analyzed Tracks", "CALCULATE(COUNTROWS(Tracks), Tracks[is_analyzed] = TRUE())", "#,0"),
            _measure(
                "Pct Analyzed",
                "DIVIDE([Analyzed Tracks], [Track Count], 0)",
                "0.0%",
            ),
            _measure(
                "Avg Duration (min)",
                "AVERAGEX(Tracks, Tracks[duration_seconds]) / 60",
                "0.00",
            ),
        ],
        "partitions": [
            {
                "name": "Tracks-part",
                "source": {"type": "m", "expression": _m_tracks()},
            }
        ],
        "annotations": [{"name": "_TM_ExtProp_QueryDefinition", "value": "tracks"}],
    }


def _table_audio_features():
    num_cols = [
        ("tempo", "double", "0.00", "Rhythm"),
        ("beat_strength", "double", "0.000", "Rhythm"),
        ("tempo_stability", "double", "0.000", "Rhythm"),
        ("loudness_mean", "double", "0.00", "Dynamics"),
        ("loudness_std", "double", "0.00", "Dynamics"),
        ("dynamic_range", "double", "0.00", "Dynamics"),
        ("energy", "double", "0.000", "Timbre"),
        ("brightness", "double", "0.000", "Timbre"),
        ("warmth", "double", "0.000", "Timbre"),
        ("zero_crossing_rate", "double", "0.0000", "Timbre"),
        ("key_confidence", "double", "0.000", "Tonal"),
    ]
    cols = [
        _col("id", "int64", hidden=True),
        _col("track_id", "int64", hidden=True),
        _col("key_num", "int64", display="Tonal"),
        _col("mode", "int64", display="Tonal"),
    ]
    for cname, dtype, fmt, folder in num_cols:
        cols.append(_col(cname, dtype, fmt, display=folder))

    # Add a Key Name calculated column
    cols.append({
        "name": "key_name",
        "dataType": "string",
        "expression": (
            'SWITCH(AudioFeatures[key_num], '
            '0,"C", 1,"C#", 2,"D", 3,"D#", 4,"E", 5,"F", '
            '6,"F#", 7,"G", 8,"G#", 9,"A", 10,"A#", 11,"B", "Unknown")'
        ),
        "displayFolder": "Tonal",
    })
    cols.append({
        "name": "mode_name",
        "dataType": "string",
        "expression": 'IF(AudioFeatures[mode] = 1, "Major", "Minor")',
        "displayFolder": "Tonal",
    })

    measures = [
        _measure("Avg Tempo", "AVERAGE(AudioFeatures[tempo])", "0.0", "Averages"),
        _measure("Avg Energy", "AVERAGE(AudioFeatures[energy])", "0.000", "Averages"),
        _measure("Avg Loudness", "AVERAGE(AudioFeatures[loudness_mean])", "0.0 dB", "Averages"),
        _measure("Avg Brightness", "AVERAGE(AudioFeatures[brightness])", "0.000", "Averages"),
        _measure("Avg Warmth", "AVERAGE(AudioFeatures[warmth])", "0.000", "Averages"),
        _measure("Avg Beat Strength", "AVERAGE(AudioFeatures[beat_strength])", "0.000", "Averages"),
        _measure("Avg Dynamic Range", "AVERAGE(AudioFeatures[dynamic_range])", "0.0", "Averages"),
        _measure("Max Tempo", "MAX(AudioFeatures[tempo])", "0.0", "Extremes"),
        _measure("Min Tempo", "MIN(AudioFeatures[tempo])", "0.0", "Extremes"),
        _measure("Max Loudness", "MAX(AudioFeatures[loudness_mean])", "0.0", "Extremes"),
    ]

    return {
        "name": "AudioFeatures",
        "columns": cols,
        "measures": measures,
        "partitions": [
            {
                "name": "AudioFeatures-part",
                "source": {"type": "m", "expression": _m_audio_features()},
            }
        ],
    }


def _table_genres():
    return {
        "name": "Genres",
        "columns": [
            _col("id", "int64", hidden=True),
            _col("name", "string"),
            _col("description", "string"),
        ],
        "partitions": [
            {
                "name": "Genres-part",
                "source": {"type": "m", "expression": _m_genres()},
            }
        ],
    }


def _table_artists():
    return {
        "name": "Artists",
        "columns": [
            _col("id", "int64", hidden=True),
            _col("name", "string"),
            _col("country", "string"),
        ],
        "partitions": [
            {
                "name": "Artists-part",
                "source": {"type": "m", "expression": _m_artists()},
            }
        ],
    }


def _table_track_genres():
    return {
        "name": "TrackGenres",
        "isHidden": True,
        "columns": [
            _col("track_id", "int64"),
            _col("genre_id", "int64"),
        ],
        "partitions": [
            {
                "name": "TrackGenres-part",
                "source": {"type": "m", "expression": _m_track_genres()},
            }
        ],
    }


def _table_date():
    return {
        "name": "DateDim",
        "columns": [
            _col("Year", "int64"),
            _col("Decade", "int64"),
        ],
        "partitions": [
            {
                "name": "DateDim-part",
                "source": {"type": "m", "expression": _m_date()},
            }
        ],
    }


def _relationships():
    def rel(from_table, from_col, to_table, to_col, active=True):
        return {
            "name": f"{from_table}_{from_col}-{to_table}_{to_col}",
            "fromTable": from_table,
            "fromColumn": from_col,
            "toTable": to_table,
            "toColumn": to_col,
            "isActive": active,
        }

    return [
        rel("Tracks", "id", "AudioFeatures", "track_id"),
        rel("Tracks", "id", "TrackGenres", "track_id"),
        rel("TrackGenres", "genre_id", "Genres", "id"),
        rel("Tracks", "artist_id", "Artists", "id"),
        rel("Tracks", "release_year", "DateDim", "Year"),
    ]


def _expression_db_path():
    return {
        "name": "db_path",
        "kind": "m",
        "expression": [
            f'"{ACCDB_PATH}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
        ],
        "annotations": [
            {"name": "PBI_NavigationStepName", "value": "Navigation"},
            {"name": "PBI_ResultType", "value": "Text"},
        ],
    }


# ---------------------------------------------------------------------------
# 2. Report/Layout — 5 dashboard pages
# ---------------------------------------------------------------------------

# Page dimensions (Power BI uses 1/100th of a point = 1 unit)
PG_W = 1280
PG_H = 720

THEME_COLOR = "#4A90D9"
ACCENT_COLOR = "#E8734A"


def _visual(x, y, w, h, vtype, config_dict, z=0, tab=0):
    """Build a visualContainer entry."""
    config_dict.setdefault("name", f"vc_{x}_{y}")
    config_dict.setdefault("layouts", [])
    if not config_dict["layouts"]:
        config_dict["layouts"] = [
            {
                "id": 0,
                "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": tab},
            }
        ]
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": json.dumps(config_dict, ensure_ascii=False),
        "filters": "[]",
        "tabOrder": tab,
    }


def _card_visual(x, y, w, h, query_ref, title, color=None):
    """Simple KPI card."""
    cfg = {
        "name": f"card_{x}_{y}",
        "layouts": [
            {"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}
        ],
        "singleVisual": {
            "visualType": "card",
            "projections": {"Values": [{"queryRef": query_ref, "active": False}]},
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "m", "Entity": query_ref.split("(")[1].rstrip(")").split(".")[0], "Type": 0}]
                if "(" in query_ref else [],
                "Select": [{"Measure": {"Expression": {"MeasureRef": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": query_ref.split(".")[-1]}}, "Name": query_ref}}]
                if "." in query_ref else [],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "card", cfg)


def _textbox(x, y, w, h, text, font_size=18, bold=True, color="#2C3E50"):
    cfg = {
        "name": f"txt_{x}_{y}",
        "layouts": [
            {"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}
        ],
        "singleVisual": {
            "visualType": "textbox",
            "vcObjects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": text,
                                            "textRunStyle": {
                                                "fontFamily": "Segoe UI",
                                                "fontSize": f"{font_size}pt",
                                                "bold": bold,
                                                "color": {"solid": {"color": color}},
                                            },
                                        }
                                    ],
                                    "horizontalTextAlignment": "Left",
                                }
                            ]
                        }
                    }
                ]
            },
        },
    }
    return _visual(x, y, w, h, "textbox", cfg)


def _bar_chart(x, y, w, h, title, category_entity, category_col, value_entity, value_measure):
    from_a = {"Name": "a", "Entity": category_entity, "Type": 0}
    from_b = {"Name": "b", "Entity": value_entity, "Type": 0}
    cfg = {
        "name": f"bar_{x}_{y}",
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "barChart",
            "projections": {
                "Category": [{"queryRef": f"a.{category_col}", "active": False}],
                "Y": [{"queryRef": f"b.{value_measure}", "active": False}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [from_a, from_b],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": category_col}, "Name": f"a.{category_col}"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "b"}}, "Property": value_measure}, "Name": f"b.{value_measure}"},
                ],
                "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "b"}}, "Property": value_measure}}}],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "barChart", cfg)


def _line_chart(x, y, w, h, title, axis_entity, axis_col, value_entity, value_measure):
    from_a = {"Name": "a", "Entity": axis_entity, "Type": 0}
    from_b = {"Name": "b", "Entity": value_entity, "Type": 0}
    cfg = {
        "name": f"line_{x}_{y}",
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "lineChart",
            "projections": {
                "Category": [{"queryRef": f"a.{axis_col}", "active": False}],
                "Y": [{"queryRef": f"b.{value_measure}", "active": False}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [from_a, from_b],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": axis_col}, "Name": f"a.{axis_col}"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "b"}}, "Property": value_measure}, "Name": f"b.{value_measure}"},
                ],
                "OrderBy": [{"Direction": 1, "Expression": {"Column": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": axis_col}}}],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "lineChart", cfg)


def _donut_chart(x, y, w, h, title, category_entity, category_col, value_entity, value_measure):
    cfg = {
        "name": f"donut_{x}_{y}",
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "donutChart",
            "projections": {
                "Category": [{"queryRef": f"Genres.name", "active": False}],
                "Y": [{"queryRef": f"Tracks.Track Count", "active": False}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [
                    {"Name": "g", "Entity": "Genres", "Type": 0},
                    {"Name": "t", "Entity": "Tracks", "Type": 0},
                ],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "g"}}, "Property": "name"}, "Name": "Genres.name"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": "Track Count"}, "Name": "Tracks.Track Count"},
                ],
                "OrderBy": [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": "Track Count"}}}],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "donutChart", cfg)


def _scatter_chart(x, y, w, h, title):
    cfg = {
        "name": f"scatter_{x}_{y}",
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "scatterChart",
            "projections": {
                "X": [{"queryRef": "AudioFeatures.Avg Tempo", "active": False}],
                "Y": [{"queryRef": "AudioFeatures.Avg Energy", "active": False}],
                "Details": [{"queryRef": "Tracks.artist_name", "active": False}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [
                    {"Name": "a", "Entity": "AudioFeatures", "Type": 0},
                    {"Name": "t", "Entity": "Tracks", "Type": 0},
                ],
                "Select": [
                    {"Measure": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": "Avg Tempo"}, "Name": "AudioFeatures.Avg Tempo"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "a"}}, "Property": "Avg Energy"}, "Name": "AudioFeatures.Avg Energy"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": "artist_name"}, "Name": "Tracks.artist_name"},
                ],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "scatterChart", cfg)


def _table_visual(x, y, w, h, title, columns):
    """Multi-column table visual."""
    from_refs = {}
    select = []
    projections_vals = []
    for entity, col, qref in columns:
        alias = entity[0].lower()
        if entity not in from_refs:
            from_refs[entity] = {"Name": alias, "Entity": entity, "Type": 0}
        projections_vals.append({"queryRef": qref, "active": False})
        if col.startswith("(Measure)"):
            prop = col.replace("(Measure)", "").strip()
            select.append({"Measure": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop}, "Name": qref})
        else:
            select.append({"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": col}, "Name": qref})

    cfg = {
        "name": f"tbl_{x}_{y}",
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "tableEx",
            "projections": {"Values": projections_vals},
            "prototypeQuery": {
                "Version": 2,
                "From": list(from_refs.values()),
                "Select": select,
                "OrderBy": [{"Direction": 1, "Expression": {"Column": {"Expression": {"SourceRef": {"Source": list(from_refs.values())[0]["Name"]}}, "Property": columns[0][1]}}}] if columns else [],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "tableEx", cfg)


def _clustered_bar(x, y, w, h, title, series_entity, series_col, cat_entity, cat_col, val_entity, val_measure):
    cfg = {
        "name": f"cbar_{x}_{y}",
        "layouts": [{"id": 0, "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "clusteredBarChart",
            "projections": {
                "Category": [{"queryRef": f"{cat_entity}.{cat_col}", "active": False}],
                "Series": [{"queryRef": f"{series_entity}.{series_col}", "active": False}],
                "Y": [{"queryRef": f"{val_entity}.{val_measure}", "active": False}],
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [
                    {"Name": "c", "Entity": cat_entity, "Type": 0},
                    {"Name": "s", "Entity": series_entity, "Type": 0},
                    {"Name": "v", "Entity": val_entity, "Type": 0},
                ],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col}, "Name": f"{cat_entity}.{cat_col}"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": series_col}, "Name": f"{series_entity}.{series_col}"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "v"}}, "Property": val_measure}, "Name": f"{val_entity}.{val_measure}"},
                ],
            },
            "vcObjects": {
                "title": [{"properties": {"text": {"expr": {"Literal": {"Value": f"'{title}'"}}}, "show": {"expr": {"Literal": {"Value": "true"}}}}}],
            },
        },
    }
    return _visual(x, y, w, h, "clusteredBarChart", cfg)


# ---- Page builders ----

def _page_overview():
    """Page 1: Collection Overview"""
    visuals = [
        _textbox(16, 16, 1248, 60, "SonicLens — Collection Overview", 22, True, "#2C3E50"),
        # KPI cards row
        _card_visual(16, 90, 290, 130, "Tracks.Track Count", "Total Tracks"),
        _card_visual(320, 90, 290, 130, "AudioFeatures.Avg Tempo", "Avg Tempo (BPM)"),
        _card_visual(624, 90, 290, 130, "AudioFeatures.Avg Energy", "Avg Energy"),
        _card_visual(928, 90, 290, 130, "AudioFeatures.Avg Loudness", "Avg Loudness (dB)"),
        # Genre donut chart
        _donut_chart(16, 240, 400, 460, "Tracks by Genre", "Genres", "name", "Tracks", "Track Count"),
        # Top artists bar chart
        _bar_chart(430, 240, 820, 460, "Tracks per Artist", "Tracks", "artist_name", "Tracks", "Track Count"),
    ]
    return _build_section("Overview", "Collection Overview", visuals)


def _page_distributions():
    """Page 2: Feature Distributions"""
    visuals = [
        _textbox(16, 16, 1248, 60, "SonicLens — Feature Distributions", 22, True, "#2C3E50"),
        _bar_chart(16, 90, 600, 290, "Tempo Distribution by Artist", "Tracks", "artist_name", "AudioFeatures", "Avg Tempo"),
        _bar_chart(630, 90, 630, 290, "Energy by Artist", "Tracks", "artist_name", "AudioFeatures", "Avg Energy"),
        _bar_chart(16, 400, 600, 290, "Loudness by Artist (dB)", "Tracks", "artist_name", "AudioFeatures", "Avg Loudness"),
        _bar_chart(630, 400, 630, 290, "Brightness by Artist", "Tracks", "artist_name", "AudioFeatures", "Avg Brightness"),
    ]
    return _build_section("Distributions", "Feature Distributions", visuals)


def _page_genre_comparison():
    """Page 3: Genre Comparison"""
    visuals = [
        _textbox(16, 16, 1248, 60, "SonicLens — Genre Comparison", 22, True, "#2C3E50"),
        _bar_chart(16, 90, 600, 290, "Avg Tempo by Genre", "Genres", "name", "AudioFeatures", "Avg Tempo"),
        _bar_chart(630, 90, 630, 290, "Avg Energy by Genre", "Genres", "name", "AudioFeatures", "Avg Energy"),
        _bar_chart(16, 400, 600, 290, "Avg Loudness by Genre (dB)", "Genres", "name", "AudioFeatures", "Avg Loudness"),
        _bar_chart(630, 400, 630, 290, "Avg Brightness by Genre", "Genres", "name", "AudioFeatures", "Avg Brightness"),
    ]
    return _build_section("GenreComparison", "Genre Comparison", visuals)


def _page_temporal_trends():
    """Page 4: Temporal Trends"""
    visuals = [
        _textbox(16, 16, 1248, 60, "SonicLens — Temporal Trends", 22, True, "#2C3E50"),
        _line_chart(16, 90, 600, 290, "Avg Tempo Trend by Decade", "DateDim", "Decade", "AudioFeatures", "Avg Tempo"),
        _line_chart(630, 90, 630, 290, "Avg Energy Trend by Decade", "DateDim", "Decade", "AudioFeatures", "Avg Energy"),
        _line_chart(16, 400, 600, 290, "Avg Loudness Trend by Decade", "DateDim", "Decade", "AudioFeatures", "Avg Loudness"),
        _bar_chart(630, 400, 630, 290, "Track Count by Decade", "DateDim", "Decade", "Tracks", "Track Count"),
    ]
    return _build_section("TemporalTrends", "Temporal Trends", visuals)


def _page_track_comparison():
    """Page 5: Track Comparison"""
    visuals = [
        _textbox(16, 16, 1248, 60, "SonicLens — Track Comparison", 22, True, "#2C3E50"),
        _scatter_chart(16, 90, 500, 430, "Energy vs Tempo by Artist"),
        _table_visual(530, 90, 734, 430, "All Tracks with Features", [
            ("Tracks", "track_title", "Tracks.track_title"),
            ("Tracks", "artist_name", "Tracks.artist_name"),
            ("Tracks", "release_year", "Tracks.release_year"),
            ("AudioFeatures", "tempo", "AudioFeatures.tempo"),
            ("AudioFeatures", "energy", "AudioFeatures.energy"),
            ("AudioFeatures", "loudness_mean", "AudioFeatures.loudness_mean"),
            ("AudioFeatures", "brightness", "AudioFeatures.brightness"),
        ]),
        _bar_chart(16, 540, 1248, 165, "Warmth vs Brightness by Artist", "Tracks", "artist_name", "AudioFeatures", "Avg Warmth"),
    ]
    return _build_section("TrackComparison", "Track Comparison", visuals)


def _build_section(name, display_name, visuals):
    return {
        "id": 0,
        "name": f"ReportSection{name}",
        "displayName": display_name,
        "width": PG_W,
        "height": PG_H,
        "visualContainers": visuals,
        "config": json.dumps({"defaultDrillFilterOtherVisuals": True}),
        "filters": "[]",
        "ordinal": 0,
    }


def build_report_layout() -> str:
    sections = [
        _page_overview(),
        _page_distributions(),
        _page_genre_comparison(),
        _page_temporal_trends(),
        _page_track_comparison(),
    ]
    # Assign ordinals
    for i, s in enumerate(sections):
        s["ordinal"] = i

    layout = {
        "id": 0,
        "resourcePackages": [],
        "sections": sections,
        "config": json.dumps({
            "version": "5.43",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU06", "version": "5.43.0", "type": 2}
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "filterConfig": {"type": 1},
        }),
        "layoutOptimization": 0,
    }
    return json.dumps(layout, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 3. Supporting files
# ---------------------------------------------------------------------------

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="json" ContentType="application/json" />
  <Default Extension="xml" ContentType="application/xml" />
  <Override PartName="/DataModelSchema" ContentType="application/json" />
  <Override PartName="/DiagramLayout" ContentType="application/json" />
  <Override PartName="/Report/Layout" ContentType="application/json" />
  <Override PartName="/SecurityBindings" ContentType="application/json" />
  <Override PartName="/Settings" ContentType="application/json" />
  <Override PartName="/Version" ContentType="application/octet-stream" />
  <Override PartName="/Metadata" ContentType="application/json" />
</Types>"""

DIAGRAM_LAYOUT = json.dumps({
    "version": 1,
    "tables": [
        {"id": 0, "name": "Tracks", "x": 100, "y": 100},
        {"id": 1, "name": "AudioFeatures", "x": 500, "y": 100},
        {"id": 2, "name": "Genres", "x": 100, "y": 400},
        {"id": 3, "name": "Artists", "x": 500, "y": 400},
        {"id": 4, "name": "TrackGenres", "x": 300, "y": 280},
        {"id": 5, "name": "DateDim", "x": 800, "y": 250},
    ],
    "relationships": [],
})

SECURITY_BINDINGS = json.dumps({"version": 1, "bindings": []})

SETTINGS = json.dumps({
    "QueriesLastModifiedTime": "2025-01-01T00:00:00.000Z",
    "QueryGroupsLastModifiedTime": "2025-01-01T00:00:00.000Z",
    "ReportSettings": {"UseNewFilterPane": True, "AllowChangeFilterTypes": True},
    "Version": 1,
})

METADATA = json.dumps({
    "version": "1.0.0",
    "createdFromTemplate": True,
    "dataSourceDeclarations": {
        "DatabaseQuery": f'Access.Database("{ACCDB_PATH}")',
    },
})

VERSION = "2.136.1478.0"


# ---------------------------------------------------------------------------
# 4. Package everything into .pbit
# ---------------------------------------------------------------------------

def create_pbit():
    os.makedirs(str(DB_DIR), exist_ok=True)

    if os.path.exists(PBIT_PATH):
        os.remove(PBIT_PATH)

    print(f"[INFO] Building DataModelSchema...")
    dm_schema = build_data_model_schema()

    print(f"[INFO] Building Report/Layout (5 pages)...")
    report_layout = build_report_layout()

    print(f"[INFO] Packaging {PBIT_PATH}...")
    with zipfile.ZipFile(PBIT_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML.encode("utf-8"))
        zf.writestr("DataModelSchema", dm_schema.encode("utf-8"))
        zf.writestr("DiagramLayout", DIAGRAM_LAYOUT.encode("utf-8"))
        zf.writestr("Report/Layout", report_layout.encode("utf-8"))
        zf.writestr("SecurityBindings", SECURITY_BINDINGS.encode("utf-8"))
        zf.writestr("Settings", SETTINGS.encode("utf-8"))
        zf.writestr("Metadata", METADATA.encode("utf-8"))
        zf.writestr("Version", VERSION.encode("utf-8"))

    size_kb = os.path.getsize(PBIT_PATH) // 1024
    print(f"\n{'='*60}")
    print(f"  SonicLens Power BI Template")
    print(f"{'='*60}")
    print(f"  File   : {PBIT_PATH}")
    print(f"  Size   : {size_kb} KB")
    print(f"\n  Pages  :")
    print(f"    1. Collection Overview")
    print(f"    2. Feature Distributions")
    print(f"    3. Genre Comparison")
    print(f"    4. Temporal Trends")
    print(f"    5. Track Comparison")
    print(f"\n  Tables : Tracks, AudioFeatures, Genres, Artists,")
    print(f"           TrackGenres, DateDim")
    print(f"\n  Measures (key):")
    print(f"    Tracks      : Track Count, Analyzed Tracks, Pct Analyzed")
    print(f"    AudioFeatures: Avg Tempo, Avg Energy, Avg Loudness,")
    print(f"                   Avg Brightness, Avg Warmth, ...")
    print(f"\n  How to open:")
    print(f"    1. Double-click SonicLens.pbit in Power BI Desktop")
    print(f"    2. When prompted for 'db_path', enter the full path to")
    print(f"       SonicLens.accdb  (or leave default and hit Load)")
    print(f"    3. Power BI will load all 5 pages with live data")
    print(f"{'='*60}\n")


def main():
    print("=" * 60)
    print("  SonicLens - Power BI Template Builder")
    print("=" * 60)
    create_pbit()


if __name__ == "__main__":
    main()
