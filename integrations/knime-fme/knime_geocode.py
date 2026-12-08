# Body of the KNIME "Python Script" node / component: one input table, one output table.
# Flow variables (the component's settings): gridpin_column — the address column; gridpin_sheet — the path of a country
# file (.bin), or a country code whose file was downloaded with gridpin.sheets.fetch.
import knime.scripting.io as knio
import gridpin

variables = knio.flow_variables
column = str(variables.get("gridpin_column") or "Address")
sheet = str(variables.get("gridpin_sheet") or "").strip()
if not sheet:
    raise ValueError("Set the country file: a path to a .bin file or a country code such as fr.")

df = knio.input_tables[0].to_pandas()
if column not in df.columns:
    raise ValueError(f"The input table has no column {column!r}. Its columns: {', '.join(map(str, df.columns))}")
# Every row stays. Adds gp_lat, gp_lon, gp_precision, gp_confidence, gp_weak, gp_match_status and the matched address.
knio.output_tables[0] = knio.Table.from_pandas(gridpin.geocode_df(df, column, sheet))
