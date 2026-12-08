"""
build_report.py
---------------
Writes the Power BI report pages (PBIR format) and the blue theme for the
Last-Mile report.

Round 1: theme + Overview page
    header band, 4 slicers, 5 KPI cards with "vs last year" lines,
    monthly trend (this period vs last year), Azure Maps city bubbles,
    city table, footer.

Design: instructor's Board Dashboard Design System, recoloured to the
blue + charcoal palette agreed on 5 Dec 2026.

Output: powerbi/LastMile_Delivery.Report/

This project uses fictional data generated with Python.
It does not contain any real company data.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "powerbi" / "LastMile_Delivery.Report"
PAGE_ID = "6833bab0988ce880a1ce"            # page created by Power BI, reused as Overview
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
MEASURES = "Key Measures"

BLUE, NAVY, CHARCOAL, SLATE = "#3861AA", "#020822", "#24212E", "#657275"
LIGHT_BLUE, TINT, PAGE_BG, WHITE = "#AFC0DD", "#D9E2F1", "#F5F7FB", "#FFFFFF"
GOOD, BAD = "#2E7D5B", "#C0392B"
SHAPE_MAP_ITEM = "saudi_regions04471807330383948.json"   # name Power BI gave the custom map resource
MAP_EXTENT = (34.0, 56.0, 15.8, 32.6)       # lon min, lon max, lat min, lat max of saudi_outline.png
FOOTER = "This project uses fictional data generated with Python. It does not contain any real company data."


# ---------------------------------------------------------------------------
# Small helpers for PBIR expressions
# ---------------------------------------------------------------------------
def lit(value):
    return {"expr": {"Literal": {"Value": value}}}


def text(value):
    return lit("'" + value.replace("'", "''") + "'")


def solid(color):
    return {"solid": {"color": text(color)}}


def measure_color(name):
    return {"solid": {"color": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": MEASURES}}, "Property": name}}}}}


def measure(name, display=None):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURES}}, "Property": name}},
            "queryRef": f"{MEASURES}.{name}", "nativeQueryRef": name,
            **({"displayName": display} if display else {})}


# Names shown to report users instead of database column names
DISPLAY = {
    "city_name": "City", "region": "Region", "station_type": "Station type", "station_label": "Station",
    "month_start": "Month", "season": "Season", "weekday_name": "Day", "merchant_name": "Merchant",
    "time_band_label": "Time of day", "driver_type": "Driver type", "payment_type": "Payment type",
    "payment_method": "Payment method", "year": "Year", "reason_short": "Reason",
    "month_period_short": "Day of month", "days_hub_to_delivery": "Days", "driver_label": "Driver",
    "home_station": "Station", "longitude": "Longitude", "latitude": "Latitude",
}


def avg_column(table, col):
    return {"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": table}},
                                                                "Property": col}}, "Function": 1}},
            "queryRef": f"Avg({table}.{col})", "nativeQueryRef": f"Average of {col}",
            "displayName": DISPLAY.get(col, col)}


def column(table, col, display=None):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
            "queryRef": f"{table}.{col}", "nativeQueryRef": col,
            "displayName": display or DISPLAY.get(col, col)}


def container(title=None, background=True, title_size=9):
    objs = {
        "background": [{"properties": {"show": lit("true" if background else "false"),
                                       "color": solid(WHITE), "transparency": lit("0D")}}],
        "border": [{"properties": {"show": lit("false")}}],
        "dropShadow": [{"properties": {"show": lit("false")}}],
        "visualHeader": [{"properties": {"show": lit("false")}}],
    }
    if title:
        objs["title"] = [{"properties": {"show": lit("true"), "text": text(title),
                                         "fontColor": solid(CHARCOAL), "fontSize": lit(f"{title_size}D"),
                                         "bold": lit("true")}}]
    else:
        objs["title"] = [{"properties": {"show": lit("false")}}]
    return objs


VISUALS = []


def add(name, x, y, w, h, visual, z=None):
    VISUALS.append({
        "$schema": VC_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z if z is not None else len(VISUALS) * 1000,
                     "height": h, "width": w, "tabOrder": len(VISUALS) * 1000},
        "visual": visual,
    })


def textbox(name, x, y, w, h, runs, background=False):
    paragraphs = [{"textRuns": [{"value": t, "textStyle": style} for t, style in para]} for para in runs]
    add(name, x, y, w, h, {
        "visualType": "textbox",
        "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
        "visualContainerObjects": {**container(background=background),
                                   "padding": [{"properties": {"top": lit("0D"), "bottom": lit("0D"),
                                                               "left": lit("0D"), "right": lit("0D")}}]},
        "drillFilterOtherVisuals": True,
    })


def rectangle(name, x, y, w, h, color):
    add(name, x, y, w, h, {
        "visualType": "shape",
        "objects": {
            "shape": [{"properties": {"tileShape": text("rectangle")}}],
            "fill": [{"properties": {"show": lit("true"), "fillColor": solid(color), "transparency": lit("0D")},
                      "selector": {"id": "default"}}],
            "outline": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}],
        },
        "visualContainerObjects": container(background=False),
        "drillFilterOtherVisuals": True,
    })


DEFAULT_YEAR = 2026
SYNC = {("Calendar", "year"): "Year", ("Station", "region"): "Region"}


def slicer(name, x, y, w, h, table, col, header, exclude=None):
    add(name, x, y, w, h, {
        "visualType": "slicer",
        "query": {"queryState": {"Values": {"projections": [column(table, col)]}}},
        "objects": {
            "data": [{"properties": {"mode": text("Dropdown")}}],
            "header": [{"properties": {"show": lit("true"), "text": text(header),
                                       "fontColor": solid(SLATE), "textSize": lit("9D")}}],
            "items": [{"properties": {"fontColor": solid(CHARCOAL), "textSize": lit("10D")}}],
        },
        "visualContainerObjects": container(),
        "drillFilterOtherVisuals": True,
    })
    vc = VISUALS[-1]
    if (table, col) == ("Calendar", "year"):
        vc["visual"]["objects"]["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2, "From": [{"Name": "c", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": col}}],
                "Values": [[{"Literal": {"Value": f"{DEFAULT_YEAR}L"}}]]}}}]}}}}]
    if (table, col) in SYNC:
        vc["visual"]["syncGroup"] = {"groupName": SYNC[(table, col)], "fieldChanges": True, "filterChanges": True}
    if exclude:
        vc["filterConfig"] = {"filters": [exclude_filter(table, col, exclude, f"Hide{exclude}")]}


def kpi_card(name, x, y, w, label, value_measure, text_measure, color_measure, precision=1, value_name=None):
    add(value_name or f"{name}Value", x, y, w, 64, {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [measure(value_measure)]}}},
        "objects": {
            "labels": [{"properties": {"color": solid(BLUE), "fontSize": lit("24D"), "labelDisplayUnits": lit("0D"),
                                       "labelPrecision": lit(f"{precision}L")}}],
            "categoryLabels": [{"properties": {"show": lit("false")}}],
        },
        "visualContainerObjects": container(title=label, title_size=9),
        "drillFilterOtherVisuals": True,
    })
    add(f"{name}Delta", x, y + 64, w, 28, {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [measure(text_measure)]}}},
        "objects": {
            "labels": [{"properties": {"color": measure_color(color_measure), "fontSize": lit("10D")}}],
            "categoryLabels": [{"properties": {"show": lit("false")}}],
        },
        "visualContainerObjects": container(),
        "drillFilterOtherVisuals": True,
    })


# ---------------------------------------------------------------------------
# Shared page parts
# ---------------------------------------------------------------------------
def head(size, color, bold=False):
    return {"fontSize": f"{size}pt", "color": color, **({"fontWeight": "bold"} if bold else {})}


def page_header(question, title):
    rectangle("HeaderBand", 0, 0, 1280, 66, NAVY)
    rectangle("HeaderAccent", 0, 66, 1280, 4, BLUE)
    # Two separate text boxes, so neither line can be clipped at any zoom level
    textbox("HeaderQuestion", 20, 6, 760, 24, [
        [(f"LAST-MILE ANALYTICS  ·  {question}", head(9, LIGHT_BLUE, True))],
    ])
    textbox("HeaderTitle", 20, 26, 760, 40, [
        [(title, head(20, WHITE, True))],
    ])
    textbox("HeaderAsOf", 1040, 10, 200, 18, [[("Data as of", head(8, LIGHT_BLUE))]])
    VISUALS[-1]["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["horizontalTextAlignment"] = "center"
    add("HeaderAsOfDate", 1040, 26, 200, 36, {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [measure("Data As Of Text", "Data as of")]}}},
        "objects": {
            "labels": [{"properties": {"color": solid(WHITE), "fontSize": lit("13D"),
                                       "fontFamily": text("'Segoe UI Bold', wf_segoe-ui_bold, helvetica, arial, sans-serif")}}],
            "categoryLabels": [{"properties": {"show": lit("false")}}],
        },
        "visualContainerObjects": {**container(background=False),
                                   "padding": [{"properties": {"top": lit("0D"), "bottom": lit("0D")}}]},
        "drillFilterOtherVisuals": True,
    })
    # Page buttons, in the free space right of the slicers
    add("PageNav", 880, 84, 376, 44, {
        "visualType": "pageNavigator",
        "objects": {
            "shape": [{"properties": {"tileShape": text("rectangleRounded"), "roundEdge": lit("6L")}}],
            "fill": [{"properties": {"show": lit("true"), "fillColor": solid(WHITE), "transparency": lit("0D")},
                      "selector": {"id": "default"}},
                     {"properties": {"fillColor": solid(NAVY)}, "selector": {"id": "selected"}},
                     {"properties": {"fillColor": solid(TINT)}, "selector": {"id": "hover"}}],
            "text": [{"properties": {"show": lit("true"), "fontColor": solid(CHARCOAL), "fontSize": lit("9D")},
                      "selector": {"id": "default"}},
                     {"properties": {"fontColor": solid(WHITE), "bold": lit("true")}, "selector": {"id": "selected"}}],
            "outline": [{"properties": {"show": lit("true"), "lineColor": solid(LIGHT_BLUE), "weight": lit("1D")},
                         "selector": {"id": "default"}}],
        },
        "visualContainerObjects": container(background=False),
        "drillFilterOtherVisuals": True,
    })


def standard_slicers():
    slicer("SlicerYear", 24, 78, 200, 54, "Calendar", "year", "Year")
    slicer("SlicerRegion", 236, 78, 200, 54, "Station", "region", "Region")
    slicer("SlicerStationType", 448, 78, 200, 54, "Station", "station_type", "Station type")
    slicer("SlicerPayment", 660, 78, 200, 54, "Shipment", "payment_type", "Payment type")


def value_card(name, x, y, w, h, label, value_measure, precision=1, caption=""):
    """KPI card without a last-year line: value on top, a short grey caption below (same layout as kpi_card)."""
    add(name, x, y, w, 64, {
        "visualType": "card",
        "query": {"queryState": {"Values": {"projections": [measure(value_measure)]}}},
        "objects": {
            "labels": [{"properties": {"color": solid(BLUE), "fontSize": lit("24D"), "labelDisplayUnits": lit("0D"),
                                       "labelPrecision": lit(f"{precision}L")}}],
            "categoryLabels": [{"properties": {"show": lit("false")}}],
        },
        "visualContainerObjects": container(title=label, title_size=9),
        "drillFilterOtherVisuals": True,
    })
    textbox(f"{name}Caption", x, y + 64, w, 28, [[(caption, head(10, SLATE))]], background=True)
    vc = VISUALS[-1]["visual"]
    vc["objects"]["general"][0]["properties"]["paragraphs"][0]["horizontalTextAlignment"] = "center"
    vc["visualContainerObjects"]["padding"] = [{"properties": {"top": lit("4D"), "bottom": lit("0D"),
                                                             "left": lit("4D"), "right": lit("4D")}}]


def table(name, x, y, w, h, title, projections, sort_field, direction="Descending", widths=None,
          flag_success=False):
    add(name, x, y, w, h, {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": projections}},
                  "sortDefinition": {"sort": [{"field": sort_field["field"], "direction": direction}]}},
        "objects": {
            "columnHeaders": [{"properties": {"backColor": solid(NAVY), "fontColor": solid(WHITE), "fontSize": lit("9D")}}],
            "values": [{"properties": {"fontSize": lit("9D"), "fontColorPrimary": solid(CHARCOAL),
                                       "backColorSecondary": solid("#F7F9FC")}}],
            "total": [{"properties": {"backColor": solid(TINT), "fontColor": solid(CHARCOAL)}}],
            "grid": [{"properties": {"gridHorizontal": lit("false"), "gridVertical": lit("false")}}],
        },
        "visualContainerObjects": container(title=title),
        "drillFilterOtherVisuals": True,
    })
    objs = VISUALS[-1]["visual"]["objects"]
    if widths:
        objs["columnWidth"] = [{"properties": {"value": lit(f"{wd}D")}, "selector": {"metadata": p["queryRef"]}}
                               for p, wd in zip(projections, widths)]
    if flag_success:
        objs["values"].append({"properties": {"fontColor": measure_color("Success Font Color")},
                               "selector": {"metadata": f"{MEASURES}.Delivery Success %"}})


def bar(name, x, y, w, h, title, category, value, visual_type="clusteredBarChart", color=BLUE,
        sort_dir="Descending", precision="1L", success_colors=False):
    add(name, x, y, w, h, {
        "visualType": visual_type,
        "query": {"queryState": {"Category": {"projections": [category]}, "Y": {"projections": [value]}},
                  "sortDefinition": {"sort": [{"field": value["field"], "direction": sort_dir}]}},
        "objects": {**axis_style(),
                    "dataPoint": series_colors((value["nativeQueryRef"], color)),
                    "labels": [{"properties": {"show": lit("true"), "fontSize": lit("8D"),
                                               "labelPrecision": lit(precision)}}]},
        "visualContainerObjects": container(title=title),
        "drillFilterOtherVisuals": True,
    })
    objs = VISUALS[-1]["visual"]["objects"]
    cat = objs["categoryAxis"][0]["properties"]
    cat["innerPadding"] = lit("12L")
    if visual_type == "clusteredBarChart":
        cat["maxMarginFactor"] = lit("45L")
        objs["valueAxis"] = [{"properties": {"show": lit("false"), "showAxisTitle": lit("false")}}]
    if success_colors:
        objs["dataPoint"] = [{"properties": {"fill": measure_color("Success Bubble Color")},
                              "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]


def exclude_filter(table_name, col, value, filter_name):
    """Page filter: table[col] is not value."""
    return {"name": filter_name,
            "field": {"Column": {"Expression": {"SourceRef": {"Entity": table_name}}, "Property": col}},
            "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": table_name, "Type": 0}],
                       "Where": [{"Condition": {"Not": {"Expression": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}}],
                           "Values": [[{"Literal": {"Value": f"'{value}'"}}]]}}}}}]},
            "howCreated": "User"}


def driver_slicers():
    slicer("SlicerYear", 24, 78, 200, 54, "Calendar", "year", "Year")
    slicer("SlicerRegion", 236, 78, 200, 54, "Station", "region", "Region")
    slicer("SlicerDriverType", 448, 78, 200, 54, "Driver", "driver_type", "Driver type")
    slicer("SlicerSupplier", 660, 78, 200, 54, "Driver", "supplier", "Company or vendor")


def series_colors(*pairs):
    return [{"properties": {"fill": solid(color)}, "selector": {"metadata": f"{MEASURES}.{m}"}}
            for m, color in pairs]


def axis_style(title_off=True):
    return {
        "categoryAxis": [{"properties": {"showAxisTitle": lit("false"), "labelColor": solid(SLATE)}}],
        "valueAxis": [{"properties": {"showAxisTitle": lit("false"), "labelColor": solid(SLATE),
                                      "gridlineShow": lit("true")}}],
        "legend": [{"properties": {"show": lit("false")}}],
    }


# ---------------------------------------------------------------------------
# Page 1: Overview (1280 x 720)
# ---------------------------------------------------------------------------
def build_overview():
    page_header("HOW IS DELIVERY PERFORMING?", "Overview")
    standard_slicers()

    # KPI cards
    cards = [
        ("KpiShipments", "SHIPMENTS", "Shipments", "Shipments vs LY Text", "Shipments vs LY Color", 2),
        ("KpiSuccess", "DELIVERY SUCCESS", "Delivery Success %", "Delivery Success vs LY Text", "Delivery Success vs LY Color", 1),
        # folder name KpiFirstDay is reused for the On-Time card (visual folders cannot be deleted remotely)
        ("KpiFirstDay", "ON-TIME DELIVERY", "On-Time %", "On-Time vs LY Text", "On-Time vs LY Color"),
        ("KpiFailed", "FAILED ATTEMPTS", "Failed Attempts", "Failed Attempts vs LY Text", "Failed Attempts vs LY Color", 0),
        ("KpiRts", "RETURNED TO SENDER", "RTS %", "RTS vs LY Text", "RTS vs LY Color"),
        ("KpiCod", "COD COLLECTED (SAR)", "COD Collected", "COD Collected vs LY Text", "COD Collected vs LY Color", 2),
    ]
    width = (1232 - 5 * 12) / 6
    for i, c in enumerate(cards):
        kpi_card(c[0], round(24 + i * (width + 12)), 140, round(width), *c[1:])

    # Map: scatter chart (longitude, latitude) on a Saudi outline image.
    # Axis ranges match the image extent exactly, so bubbles sit on the right city.
    add("MapCities", 24, 244, 470, 432, {
        "visualType": "scatterChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Station", "city_name")]},
            "X": {"projections": [avg_column("Station", "longitude")]},
            "Y": {"projections": [avg_column("Station", "latitude")]},
            "Size": {"projections": [measure("Shipments")]},
            "Tooltips": {"projections": [measure("Delivery Success %"), measure("First-Day Delivery %"),
                                         measure("COD Collected")]},
        }},
        "objects": {
            "categoryAxis": [{"properties": {"show": lit("false"), "showAxisTitle": lit("false"),
                                             "start": lit(f"{MAP_EXTENT[0]}D"),
                                             "end": lit(f"{MAP_EXTENT[1]}D"), "gridlineShow": lit("false")}}],
            "valueAxis": [{"properties": {"show": lit("false"), "showAxisTitle": lit("false"),
                                          "start": lit(f"{MAP_EXTENT[2]}D"),
                                          "end": lit(f"{MAP_EXTENT[3]}D"), "gridlineShow": lit("false")}}],
            "dataPoint": [{"properties": {"fill": measure_color("Success Bubble Color")},
                           "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
            "bubbles": [{"properties": {"bubbleSize": lit("-15L")}}],
            "categoryLabels": [{"properties": {"show": lit("false")}}],
            "legend": [{"properties": {"show": lit("false")}}],
            "plotArea": [{"properties": {
                "image": {"image": {
                    "name": text("saudi_outline.png"),
                    "url": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources",
                                                             "PackageType": 1, "ItemName": "saudi_outline.png"}}},
                    "scaling": text("Fill")}},
                "transparency": lit("0D")}}],
        },
        "visualContainerObjects": container(title="Shipments by city  ·  bubble size = shipments, red = success below 93%  ·  click to filter"),
        "drillFilterOtherVisuals": True,
    })

    # Monthly trend: this period vs last year
    add("TrendMonthly", 506, 244, 750, 200, {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "month_start")]},
            "Y": {"projections": [measure("Shipments"), measure("Shipments LY")]},
        }},
        "objects": {
            "legend": [{"properties": {"show": lit("false")}}],
            "dataPoint": [
                {"properties": {"fill": solid(BLUE)}, "selector": {"metadata": f"{MEASURES}.Shipments"}},
                {"properties": {"fill": solid(CHARCOAL)}, "selector": {"metadata": f"{MEASURES}.Shipments LY"}},
            ],
            "lineStyles": [{"properties": {"strokeWidth": lit("3D")}}],
            "categoryAxis": [{"properties": {"showAxisTitle": lit("false"), "labelColor": solid(SLATE)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit("false"), "labelColor": solid(SLATE),
                                          "gridlineShow": lit("true")}}],
        },
        "visualContainerObjects": container(title="Shipments per month  ·  blue = selected period, charcoal = same month last year"),
        "drillFilterOtherVisuals": True,
    })

    # Top and bottom cities (folder name TableCities reused for the top-5 chart)
    bar("TableCities", 506, 456, 242, 220, "Top 5 cities  ·  delivery success",
        column("Station", "city_name"), measure("Top 5 City Success %", "Delivery success"), success_colors=True)
    bar("BarBottomCities", 760, 456, 242, 220, "Bottom 5 cities  ·  delivery success",
        column("Station", "city_name"), measure("Bottom 5 City Success %", "Delivery success"), sort_dir="Ascending",
        success_colors=True)
    bar("BarFailReasons", 1014, 456, 242, 220, "Why attempts fail  ·  share of failures",
        column("Failure Reason", "reason_short"), measure("Failed Attempt Share %", "Share of failures"))

    # Footer
    textbox("Footer", 24, 684, 1232, 28, [[(FOOTER, head(8, SLATE))]])


# ---------------------------------------------------------------------------
# Page 2: Delivery Performance (1280 x 720)
# ---------------------------------------------------------------------------
def build_delivery():
    page_header("WHERE AND WHEN DO WE DELIVER ON TIME?", "Delivery Performance")
    standard_slicers()

    w = (1232 - 4 * 12) / 5
    x = lambda i: round(24 + i * (w + 12))
    kpi_card("CardFirstDay", x(0), 140, round(w), "FIRST-DAY DELIVERY", "First-Day Delivery %",
             "First-Day vs LY Text", "First-Day vs LY Color", value_name="CardFirstDay")
    kpi_card("CardOnTime", x(1), 140, round(w), "ON-TIME (D+1 / D+2 / D+3)", "On-Time %",
             "On-Time vs LY Text", "On-Time vs LY Color", value_name="CardOnTime")
    value_card("CardFirstAttempt", x(2), 140, round(w), 92, "FIRST-ATTEMPT SUCCESS", "First-Attempt Success %", 1,
               "of first attempts delivered")
    value_card("CardAttempts", x(3), 140, round(w), 92, "AVG ATTEMPTS PER SHIPMENT", "Avg Attempts per Shipment", 2,
               "per completed shipment")
    value_card("CardDays", x(4), 140, round(w), 92, "AVG DAYS HUB TO DELIVERY", "Avg Days to Deliver", 1,
               "sorting hub to customer")

    # Shape Map of the 13 regions (custom map file: powerbi/maps/saudi_regions.json)
    add("MapRegions", 24, 244, 420, 432, {
        "visualType": "shapeMap",
        "query": {"queryState": {
            "Category": {"projections": [column("Station", "region")]},
            "Value": {"projections": [measure("Shipments")]},   # "Color saturation" well
            "Tooltips": {"projections": [measure("First-Day Delivery %"), measure("On-Time %"),
                                         measure("Delivery Success %")]},
        }},
        "objects": {"shape": [{"properties": {
            "map": {"geoJson": {
                "type": text("packaged"),
                "name": text("saudi_regions.json"),
                "content": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources",
                                                             "PackageType": 1, "ItemName": SHAPE_MAP_ITEM}}}}},
            "projectionEnum": text("mercator")}}],
            # light-to-dark shading by shipments (as Power BI saves it)
            "dataPoint": [{"properties": {"fillRule": {"linearGradient2": {
                "min": {"color": text("minColor")}, "max": {"color": text("maxColor")},
                "nullColoringStrategy": {"strategy": text("asZero")}}}}}]},
        "visualContainerObjects": container(title="Shipments by region  ·  darker = more shipments  ·  click to filter"),
        "drillFilterOtherVisuals": True,
    })

    add("TrendCodVsPrepaid", 456, 244, 394, 200, {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "month_start")]},
            "Y": {"projections": [measure("COD First-Day %"), measure("Prepaid First-Day %")]},
        }},
        "objects": {**axis_style(),
                    "dataPoint": series_colors(("COD First-Day %", BLUE), ("Prepaid First-Day %", CHARCOAL)),
                    "lineStyles": [{"properties": {"strokeWidth": lit("3D")}}]},
        "visualContainerObjects": container(title="First-day delivery  ·  blue = COD, charcoal = prepaid"),
        "drillFilterOtherVisuals": True,
    })
    add("SeasonCombo", 862, 244, 394, 200, {
        "visualType": "lineClusteredColumnComboChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "season")]},
            "Y": {"projections": [measure("Peak Day Shipments", "Busiest day")]},
            "Y2": {"projections": [measure("First-Day Delivery %", "First-day %")]},
            "Tooltips": {"projections": [measure("Avg Shipments per Day", "Average per day")]},
        },
            "sortDefinition": {"sort": [{"field": measure("Peak Day Shipments")["field"], "direction": "Ascending"}]}},
        "objects": {**axis_style(),
                    "dataPoint": series_colors(("Peak Day Shipments", BLUE), ("First-Day Delivery %", CHARCOAL)),
                    "labels": [{"properties": {"show": lit("true"), "fontSize": lit("8D"),
                                               "enableBackground": lit("false")}},
                               {"properties": {"labelPosition": text("InsideBase"), "color": solid(WHITE)},
                                "selector": {"metadata": f"{MEASURES}.Peak Day Shipments"}},
                               {"properties": {"labelPosition": text("Above"), "color": solid(CHARCOAL),
                                               "enableBackground": lit("true"), "backgroundColor": solid(WHITE),
                                               "backgroundTransparency": lit("0D")},
                                "selector": {"metadata": f"{MEASURES}.First-Day Delivery %"}}]},
        "visualContainerObjects": container(title="Peak seasons  ·  bars = busiest day, line = first-day %"),
        "drillFilterOtherVisuals": True,
    })

    table("TableStations", 456, 456, 300, 220, "Stations  ·  weakest first-day first", [
        column("Station", "station_label"), measure("First-Day Delivery %", "First-day"),
        measure("On-Time %", "On-time")],
        measure("First-Day Delivery %"), direction="Ascending", widths=[150, 62, 58])
    days = column("Shipment", "days_hub_to_delivery", "Days")
    add("ColDeliveryDays", 768, 456, 156, 220, {
        "visualType": "clusteredColumnChart",
        "query": {"queryState": {"Category": {"projections": [days]}, "Y": {"projections": [measure("Delivered")]}},
                  "sortDefinition": {"sort": [{"field": days["field"], "direction": "Ascending"}]}},
        "objects": {**axis_style(),
                    "categoryAxis": [{"properties": {"axisType": text("Scalar"), "showAxisTitle": lit("false"),
                                                     "labelColor": solid(SLATE)}}],
                    "dataPoint": series_colors(("Delivered", BLUE))},
        "visualContainerObjects": container(title="Days from hub to delivery (incl. truck transfer)"),
        "drillFilterOtherVisuals": True,
    })
    bar("ColMonthPeriod", 936, 456, 156, 220, "First-day % by day of month",
        column("Calendar", "month_period_short"), measure("First-Day Delivery %"),
        visual_type="clusteredColumnChart", sort_dir="Ascending", precision="0L")
    VISUALS[-1]["visual"]["query"]["sortDefinition"] = {
        "sort": [{"field": column("Calendar", "month_period_short")["field"], "direction": "Ascending"}]}
    bar("WeekdayColumns", 1104, 456, 152, 220, "First-day % by weekday",
        column("Calendar", "weekday_name"), measure("First-Day Delivery %", "First-day"),
        visual_type="clusteredBarChart", precision="0L")
    VISUALS[-1]["visual"]["query"]["sortDefinition"] = {
        "sort": [{"field": column("Calendar", "weekday_name")["field"], "direction": "Ascending"}]}

    textbox("Footer", 24, 684, 1232, 28, [[(FOOTER, head(8, SLATE))]])
    textbox("Definitions", 560, 684, 696, 28, [[(
        "First-day = delivered the same day the parcel reaches the station  ·  "
        "On-time = delivered by the promised date (D+1 to D+3 by city)", head(8, SLATE))]])
    VISUALS[-1]["visual"]["objects"]["general"][0]["properties"]["paragraphs"][0]["horizontalTextAlignment"] = "right"


# ---------------------------------------------------------------------------
# Page 3: Station Performance
# (uses the page slot and visual folder names of the earlier driver page,
#  because visual folders on the laptop cannot be deleted remotely)
# ---------------------------------------------------------------------------
def build_stations():
    page_header("WHICH STATIONS LEAD, AND WHICH FALL BEHIND?", "Station Performance")
    slicer("SlicerYear", 24, 78, 200, 54, "Calendar", "year", "Year")
    slicer("SlicerRegion", 236, 78, 200, 54, "Station", "region", "Region")
    slicer("SlicerDriverType", 448, 78, 200, 54, "Station", "station_type", "Station type")
    slicer("SlicerSupplier", 660, 78, 200, 54, "Station", "city_name", "City")
    w = (1232 - 4 * 12) / 5
    for i, (name, label, m, prec, cap) in enumerate([
            ("CardDrivers", "STATIONS", "Active Stations", 0, "active in the period"),
            ("CardPerDay", "SHIPMENTS PER STATION", "Shipments per Station", 0, "average per station"),
            ("CardFirstAttempt", "DELIVERY SUCCESS", "Delivery Success %", 1, "delivered ÷ completed"),
            ("CardCalls", "FIRST-DAY DELIVERY", "First-Day Delivery %", 1, "same day at the station"),
            ("CardCompanyShare", "RETURN RATE", "RTS %", 1, "returned ÷ completed")]):
        value_card(name, round(24 + i * (w + 12)), 140, round(w), 92, label, m, prec, cap)

    bar("BarSupplier", 24, 244, 380, 200, "Top 5 stations  ·  delivery success",
        column("Station", "station_label"), measure("Top 5 Station Success %", "Delivery success"),
        success_colors=True)
    add("ScatterDrivers", 416, 244, 440, 200, {
        "visualType": "scatterChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Station", "station_label")]},
            "Series": {"projections": [column("Station", "station_type")]},
            "X": {"projections": [measure("First-Day Delivery %", "First-day %")]},
            "Y": {"projections": [measure("Delivery Success %", "Success %")]},
            "Size": {"projections": [measure("Shipments")]},
        }},
        "objects": {
            "categoryAxis": [{"properties": {"showAxisTitle": lit("true"), "labelColor": solid(SLATE)}}],
            "valueAxis": [{"properties": {"showAxisTitle": lit("true"), "labelColor": solid(SLATE)}}],
            "legend": [{"properties": {"show": lit("true"), "position": text("Bottom")}}],
            "bubbles": [{"properties": {"bubbleSize": lit("-20L")}}],
        },
        "visualContainerObjects": container(title="Every station  ·  first-day delivery vs delivery success  ·  size = shipments"),
        "drillFilterOtherVisuals": True,
    })
    bar("ColDriverType", 868, 244, 388, 200, "Bottom 5 stations  ·  delivery success",
        column("Station", "station_label"), measure("Bottom 5 Station Success %", "Delivery success"),
        visual_type="clusteredBarChart", sort_dir="Ascending", success_colors=True)
    table("TableDrivers", 24, 456, 820, 220, "Station scorecard  ·  best delivery success first", [
        measure("Station Rank", "Rank"), column("Station", "station_label"), column("Station", "station_type", "Type"),
        measure("Shipments"), measure("Delivery Success %", "Delivery success"),
        measure("First-Day Delivery %", "First-day"), measure("On-Time %", "On-time"),
        measure("RTS %", "Returned"), measure("Wrong Address %", "Wrong address")],
        measure("Station Rank"), direction="Ascending", widths=[44, 200, 72, 76, 98, 70, 66, 70, 92],
        flag_success=True)
    add("TrendDriverType", 856, 456, 400, 220, {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "month_start")]},
            "Y": {"projections": [measure("Delivery Success %")]},
            "Series": {"projections": [column("Station", "station_type")]},
        }},
        "objects": {**axis_style(), "legend": [{"properties": {"show": lit("true"), "position": text("Bottom")}}],
                    "lineStyles": [{"properties": {"strokeWidth": lit("2D")}}]},
        "visualContainerObjects": container(title="Delivery success by month and station type"),
        "drillFilterOtherVisuals": True,
    })
    textbox("Footer", 24, 684, 1232, 28, [[(FOOTER, head(8, SLATE))]])


# ---------------------------------------------------------------------------
# Page 4: Returns and Failed Deliveries
# ---------------------------------------------------------------------------
def build_returns():
    page_header("WHY DO DELIVERIES FAIL?", "Returns and Failed Deliveries")
    standard_slicers()
    w = (1232 - 3 * 12) / 4
    x = lambda i: round(24 + i * (w + 12))
    kpi_card("CardRtsPct", x(0), 140, round(w), "RETURNED TO SENDER", "RTS %", "RTS vs LY Text", "RTS vs LY Color",
             value_name="CardRtsPct")
    kpi_card("CardFailed", x(1), 140, round(w), "FAILED ATTEMPTS", "Failed Attempts",
             "Failed Attempts vs LY Text", "Failed Attempts vs LY Color", 0, value_name="CardFailed")
    value_card("CardRtsCount", x(2), 140, round(w), 92, "SHIPMENTS RETURNED", "Returned to Sender", 0,
               "sent back to the merchant")
    value_card("CardWrongAddress", x(3), 140, round(w), 92, "FAILURES FROM WRONG ADDRESS", "Wrong Address %", 1,
               "of failed attempts")

    bar("BarReasons", 24, 244, 400, 214, "Why attempts fail  ·  share of failures",
        column("Failure Reason", "reason_short"), measure("Failed Attempt Share %", "Share of failures"))
    bar("ColRtsStationType", 24, 470, 400, 206, "Return rate by station type",
        column("Station", "station_type"), measure("RTS %", "Return rate"), visual_type="clusteredColumnChart")
    bar("BarMerchantRts", 436, 244, 400, 214, "Highest return rate  ·  top 7 merchants",
        column("Merchant", "merchant_name"), measure("Top 7 Merchant RTS %", "Return rate"))
    table("TableAddress", 436, 470, 400, 206, "Stations  ·  most wrong-address failures first", [
        column("Station", "station_label"), measure("Failed Attempts", "Failed attempts"),
        measure("Wrong Address %", "Wrong address"), measure("RTS %", "Returned")],
        measure("Wrong Address %"), widths=[150, 78, 82, 60])
    bar("ColTimeBand", 848, 244, 408, 214, "First-attempt success by time of day",
        column("Attempt", "time_band_label"), measure("First-Attempt Success %", "First-attempt success"),
        visual_type="clusteredColumnChart")
    VISUALS[-1]["visual"]["query"]["sortDefinition"] = {
        "sort": [{"field": column("Attempt", "time_band_label")["field"], "direction": "Ascending"}]}
    add("TrendRts", 848, 470, 408, 206, {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "month_start")]},
            "Y": {"projections": [measure("RTS %"), measure("RTS % LY")]},
        }},
        "objects": {**axis_style(), "dataPoint": series_colors(("RTS %", BLUE), ("RTS % LY", CHARCOAL)),
                    "lineStyles": [{"properties": {"strokeWidth": lit("3D")}}]},
        "visualContainerObjects": container(title="Return rate by month  ·  blue = selected period, charcoal = same month last year"),
        "drillFilterOtherVisuals": True,
    })
    textbox("Footer", 24, 684, 1232, 28, [[(FOOTER, head(8, SLATE))]])


# ---------------------------------------------------------------------------
# Page 5: COD and Finance
# ---------------------------------------------------------------------------
def build_finance():
    page_header("IS THE CASH COMING IN?", "COD and Finance")
    slicer("SlicerYear", 24, 78, 200, 54, "Calendar", "year", "Year")
    slicer("SlicerRegion", 236, 78, 200, 54, "Station", "region", "Region")
    slicer("SlicerDriverType", 448, 78, 200, 54, "Driver", "driver_type", "Driver type", exclude="Unknown")
    slicer("SlicerMethod", 660, 78, 200, 54, "Settlement", "payment_method", "Payment method")
    w = (1232 - 5 * 12) / 6
    x = lambda i: round(24 + i * (w + 12))
    kpi_card("CardCod", x(0), 140, round(w), "COD COLLECTED (SAR)", "COD Collected",
             "COD Collected vs LY Text", "COD Collected vs LY Color", 2, value_name="CardCod")
    for i, (name, label, m, prec, cap) in enumerate([
            ("CardPos", "PAID BY CARD (POS)", "POS Share %", 1, "of COD value"),
            ("CardAvgOrder", "AVG COD ORDER (SAR)", "Avg COD Order", 0, "per COD order"),
            ("CardPending", "COD STILL PENDING (SAR)", "COD Pending", 0, "not yet handed over"),
            ("CardShort", "SHORT CASH HANDOVERS", "Short Handover %", 1, "of cash orders"),
            ("CardDeposit", "DEPOSITED NEXT BANKING DAY", "Next-Day Deposit %", 1, "of cash deposits")], start=1):
        value_card(name, x(i), 140, round(w), 92, label, m, prec, cap)

    add("ComboCashPos", 24, 244, 720, 210, {
        "visualType": "lineStackedColumnComboChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "month_start")]},
            "Y": {"projections": [measure("POS Collected"), measure("Cash Collected")]},
            "Y2": {"projections": [measure("POS Share %")]},
        }},
        "objects": {**axis_style(),
                    "dataPoint": series_colors(("POS Collected", BLUE), ("Cash Collected", LIGHT_BLUE),
                                               ("POS Share %", CHARCOAL))},
        "visualContainerObjects": container(title="COD collected per month  ·  blue = POS, light blue = cash, line = POS share"),
        "drillFilterOtherVisuals": True,
    })
    bar("BarRegionCod", 756, 244, 500, 210, "COD collected  ·  top 7 regions (SAR)",
        column("Station", "region"), measure("Top 7 Region COD", "COD collected (SAR)"), precision="0L")
    table("TablePending", 24, 466, 620, 210, "Drivers  ·  most COD still pending first", [
        column("Driver", "driver_label"), column("Driver", "driver_type", "Type"),
        column("Driver", "home_station"), measure("Pending Orders", "Pending orders"),
        measure("COD Pending", "Pending (SAR)"), measure("Short Handover %", "Short %"),
        measure("Avg Days to Clear Short", "Days to clear")],
        measure("COD Pending"), widths=[184, 74, 54, 62, 72, 54, 62])
    add("TrendShort", 656, 466, 312, 210, {
        "visualType": "lineChart",
        "query": {"queryState": {
            "Category": {"projections": [column("Calendar", "month_start")]},
            "Y": {"projections": [measure("Short Handover %")]},
        }},
        "objects": {**axis_style(), "dataPoint": series_colors(("Short Handover %", BAD)),
                    "lineStyles": [{"properties": {"strokeWidth": lit("3D")}}]},
        "visualContainerObjects": container(title="Short cash handovers by month  ·  % of cash orders"),
        "drillFilterOtherVisuals": True,
    })
    bar("ColShortByType", 980, 466, 276, 210, "Short cash handovers by driver type",
        column("Driver", "driver_type"), measure("Short Handover %", "Short cash handovers"), visual_type="clusteredColumnChart")
    textbox("Footer", 24, 684, 1232, 28, [[(FOOTER, head(8, SLATE))]])


RETIRED = {
    "b7e3d2c1a0f948e6b5d4": ["CardFirstDayValue", "CardOnTimeValue"],
    "d4a8e6b1c3f5470d92b7": ["CardFailedValue", "CardRtsPctValue"],
    "e2c7b9d4a1f6483e85c0": ["CardCodValue"],
}

PAGE_FILTERS = {
    # Driver pages leave out attempts whose driver could not be identified
}

PAGES = [
    # (folder name, display name, builder)
    ("6833bab0988ce880a1ce", "Overview", build_overview),
    ("b7e3d2c1a0f948e6b5d4", "Delivery", build_delivery),
    ("c91f4a7e2b6d4c08a3e5", "Stations", build_stations),
    ("d4a8e6b1c3f5470d92b7", "Returns", build_returns),
    ("e2c7b9d4a1f6483e85c0", "COD Finance", build_finance),
]


# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------
def theme():
    return {
        "name": "Last-Mile Blue",
        "dataColors": [BLUE, CHARCOAL, SLATE, LIGHT_BLUE, "#7C96C6", "#1F3C73", GOOD, BAD],
        "foreground": CHARCOAL,
        "foregroundNeutralSecondary": SLATE,
        "background": WHITE,
        "backgroundLight": PAGE_BG,
        "tableAccent": BLUE,
        "good": GOOD,
        "bad": BAD,
        "neutral": SLATE,
        "maximum": "#1F3C73",
        "center": "#7C96C6",
        "minimum": TINT,
        "textClasses": {
            "title": {"fontFace": "Segoe UI Semibold", "fontSize": 10, "color": CHARCOAL},
            "label": {"fontFace": "Segoe UI", "fontSize": 9, "color": SLATE},
            "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 24, "color": BLUE},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": {"solid": {"color": WHITE}}, "transparency": 0}],
                "border": [{"show": False}],
                "dropShadow": [{"show": False}],
                "legend": [{"show": False}],
            }},
            "page": {"*": {
                "background": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}],
                "outspace": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}],
            }},
            "tableEx": {"*": {
                "columnHeaders": [{"backColor": {"solid": {"color": NAVY}}, "fontColor": {"solid": {"color": WHITE}}}],
                "total": [{"backColor": {"solid": {"color": TINT}}}],
            }},
        },
    }


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    # Theme file and registration in report.json
    write_json(REPORT / "StaticResources" / "RegisteredResources" / "LastMileBlue.json", theme())
    rep_path = REPORT / "definition" / "report.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    version = rep["themeCollection"]["baseTheme"]["reportVersionAtImport"]
    rep["themeCollection"]["customTheme"] = {"name": "LastMileBlue.json", "reportVersionAtImport": version,
                                             "type": "RegisteredResources"}
    rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"]
    rep["resourcePackages"].append({"name": "RegisteredResources", "type": "RegisteredResources",
                                    "items": [{"name": "LastMileBlue.json", "path": "LastMileBlue.json",
                                               "type": "CustomTheme"},
                                              {"name": "saudi_outline.png", "path": "saudi_outline.png",
                                               "type": "Image"},
                                              {"name": SHAPE_MAP_ITEM, "path": SHAPE_MAP_ITEM,
                                               "type": "ShapeMap"}]})
    import shutil
    shutil.copy(ROOT / "powerbi" / "maps" / "saudi_outline.png",
                REPORT / "StaticResources" / "RegisteredResources" / "saudi_outline.png")
    shutil.copy(ROOT / "powerbi" / "maps" / "saudi_regions.json",
                REPORT / "StaticResources" / "RegisteredResources" / SHAPE_MAP_ITEM)
    write_json(rep_path, rep)

    # Report setting: clicking a visual filters (not highlights) the others
    rep["settings"]["defaultFilterActionIsDataFilter"] = True
    write_json(rep_path, rep)

    pages_dir = REPORT / "definition" / "pages"
    for folder, display, builder in PAGES:
        page_dir = pages_dir / folder
        page_file = page_dir / "page.json"
        if page_file.exists():
            page = json.loads(page_file.read_text(encoding="utf-8"))
        else:
            page = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
                    "name": folder, "displayOption": "FitToPage", "height": 720, "width": 1280}
        page["displayName"] = display
        page["objects"] = {
            "background": [{"properties": {"color": solid(PAGE_BG), "transparency": lit("0D")}}],
            "outspace": [{"properties": {"color": solid(PAGE_BG), "transparency": lit("0D")}}],
        }
        page.pop("filterConfig", None)
        if folder in PAGE_FILTERS:
            page["filterConfig"] = {"filters": PAGE_FILTERS[folder]}
        write_json(page_file, page)
        VISUALS.clear()
        builder()
        for old in RETIRED.get(folder, []):
            add(old, 0, 0, 1, 1, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]}})
            VISUALS[-1]["isHidden"] = True
        for v in VISUALS:
            write_json(page_dir / "visuals" / v["name"] / "visual.json", v)
        print(f"{display}: {len(VISUALS)} visuals")

    pages_json = pages_dir / "pages.json"
    pj = json.loads(pages_json.read_text(encoding="utf-8"))
    pj["pageOrder"] = [p[0] for p in PAGES]
    pj["activePageName"] = PAGES[0][0]
    write_json(pages_json, pj)


if __name__ == "__main__":
    main()
