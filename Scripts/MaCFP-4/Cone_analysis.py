"""

Main script for Cone and gasification analysis for MaCFP-4

"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path
import re
from scipy.signal import savgol_filter
from typing import Optional, Union, List, Dict

from Utils import device_data, get_series_names, make_institution_table, device_subset, label_def, format_latex
from Utils import format_ignition, format_regular, extract_heating_rate, extract_atmosphere, get_condition_key
from Utils import DATA_DIR


#region Save plots as pdf or png
ex = 'pdf' #options 'pdf' or 'png

# TO DO: when prelim document pushed to main repo replace
'../../../matl-db-organizing-committee/' #with
'../../Documents/'

# NOTE: Sample areas are currently defined manually in get_cone_area() and get_gas_area() because the relevant
# information is not reported consistently in the submitted README files.
# These definitions should be reviewed if existing datasets are updated or new institutions are added  (last update, Sept 16, 2026).

#region create subdirectories to save plots. 
base_dir = Path('../../Documents/SCRIPT_FIGURES/MaCFP-4')
Average_dir = base_dir / 'Cone' / 'Average'
Average_dir.mkdir(parents=True, exist_ok=True)
Individual_dir = base_dir / 'Cone' / 'Individual'
Individual_dir.mkdir(parents=True, exist_ok=True)

# ------------------------------------
#region data
# ------------------------------------
#This section is used to determine what cone data is available.
Cone_Data = device_data(DATA_DIR, 'CONE')

# Exclude BUWfd R1 measurement with non-physical mass signal.
Cone_Data = [p for p in Cone_Data if 'BUWfd_Wood_Cone_50kW_hor_R1' not in p.stem]

Cone_sets = get_series_names(Cone_Data)
Gasification_Data = device_data(DATA_DIR, 'GASIFICATION') + device_data(DATA_DIR, 'CAPA') + device_data(DATA_DIR, 'FPA')
Gas_sets = get_series_names(Gasification_Data)

print('NOTE: Cone and gasification sample areas are manually defined in get_cone_area() and get_gas_area(). '
      'Review these definitions if existing datasets are updated or new institutions are added (last update, Sept 16, 2026).')

unique_conditions_cone = { '_'.join(s.split('_')[3:]) for s in Cone_sets}
unique_conditions_cone_material = sorted(set(name.split('_', 1)[1] for name in Cone_sets if '_' in name))
unique_conditions_gas = { '_'.join(s.split('_')[3:]) for s in Gas_sets}
unique_conditions_gas_material = sorted(set(name.split('_', 1)[1] for name in Gas_sets if '_' in name))
kw_values = set()
for item in unique_conditions_gas:
    match = re.search(r'\d+kW', item)
    if match:
        kw_values.add(match.group())
gas_flux = sorted(kw_values)

cone_flux = ['25kW', '30kW', '45kW', '50kW', '60kW', '75kW']
cone_color = {'25kW': 'green', '30kW': 'blue', '45kW': 'cyan', '50kW': 'black', '60kW': 'red', '75kW': 'purple'}

def get_grain_orientation(path):
    name = path.stem.lower()

    if 'parallel' in name.lower():
        return 'Parallel'

    return 'Perpendicular'

# Print tables
# print('\nAvailable gasification heat fluxes:')
# print(sorted(gas_flux))
#
# print('\nAvailable gasification conditions:')
# for item in sorted(unique_conditions_gas):
#     print(item)
def bold_total_row(latex_str):
    lines = latex_str.splitlines()

    for i, line in enumerate(lines):
        if line.strip().startswith('Total'):
            cells = line.rstrip().removesuffix(r'\\').split('&')
            cells = [f'\\textbf{{{cell.strip()}}}' for cell in cells]
            lines[i] = ' & '.join(cells) + r' \\'

    return '\n'.join(lines)

print('Cone table')

table_original = make_institution_table(Cone_Data, ['Wood'], cone_flux, ['hor'])

Cone_Data_parallel = [p for p in Cone_Data if get_grain_orientation(p) == 'Parallel']
Cone_Data_perpendicular = [p for p in Cone_Data if get_grain_orientation(p) == 'Perpendicular']

table_parallel = make_institution_table(Cone_Data_parallel, ['Wood'], cone_flux, ['hor'])
table_perpendicular = make_institution_table(Cone_Data_perpendicular, ['Wood'], cone_flux, ['hor'])

table_parallel, table_perpendicular = table_parallel.align(table_perpendicular, fill_value=0)

table_parallel = table_parallel.reindex(table_original.index, fill_value=0)
table_perpendicular = table_perpendicular.reindex(table_original.index, fill_value=0)

table = table_parallel.astype(str) + '/' + table_perpendicular.astype(str)
table.loc['Total'] = table_parallel.sum(axis=0).astype(str) + '/' + table_perpendicular.sum(axis=0).astype(str)
print(table)

latex_str = bold_total_row(format_latex(table, 'Incident Heat Flux (kW/m$^2$)'))
with open(str(base_dir) + '/Cone/Cone_hor.tex', 'w') as f:
    f.write(latex_str)


print('Gasification table')
Capa_original = make_institution_table(Gasification_Data, ['Wood'], ['N2'], ['30kW', '40kW', '50kW', '60kW', '70kW'])

Gasification_Data_parallel = [p for p in Gasification_Data if get_grain_orientation(p) == 'Parallel']
Gasification_Data_perpendicular = [p for p in Gasification_Data if get_grain_orientation(p) == 'Perpendicular']

Capa_parallel = make_institution_table(Gasification_Data_parallel, ['Wood'], ['N2'], ['30kW', '40kW', '50kW', '60kW', '70kW'])
Capa_perpendicular = make_institution_table(Gasification_Data_perpendicular, ['Wood'], ['N2'], ['30kW', '40kW', '50kW', '60kW', '70kW'])

Capa_parallel, Capa_perpendicular = Capa_parallel.align(Capa_perpendicular, fill_value=0)

Capa_parallel = Capa_parallel.reindex(Capa_original.index, fill_value=0)
Capa_perpendicular = Capa_perpendicular.reindex(Capa_original.index, fill_value=0)

Capa = Capa_parallel.astype(int).astype(str) + '/' + Capa_perpendicular.astype(int).astype(str)
Capa.loc['Total'] = Capa_parallel.sum(axis=0).astype(int).astype(str) + '/' + Capa_perpendicular.sum(axis=0).astype(int).astype(str)

print(Capa)
latex_str = bold_total_row(format_latex(Capa, 'Incident Heat Flux (kW/m$^2$)'))
with open(str(base_dir) + '/Cone/Capa.tex', 'w') as f:
    f.write(latex_str)


Gasification_original = make_institution_table(Gasification_Data, ['Wood'], sorted(gas_flux), ['hor'])
Gasification_original = Gasification_original.loc[:, Gasification_original.sum(axis=0) > 0]

Gasification_parallel = make_institution_table(Gasification_Data_parallel, ['Wood'], sorted(gas_flux), ['hor'])
Gasification_perpendicular = make_institution_table(Gasification_Data_perpendicular, ['Wood'], sorted(gas_flux), ['hor'])

Gasification_parallel, Gasification_perpendicular = Gasification_parallel.align(Gasification_perpendicular, fill_value=0)

Gasification_parallel = Gasification_parallel.reindex(index=Gasification_original.index, columns=Gasification_original.columns, fill_value=0)
Gasification_perpendicular = Gasification_perpendicular.reindex(index=Gasification_original.index, columns=Gasification_original.columns, fill_value=0)

Gasification = Gasification_parallel.astype(str) + '/' + Gasification_perpendicular.astype(str)
Gasification.loc['Total'] = Gasification_parallel.sum(axis=0).astype(str) + '/' + Gasification_perpendicular.sum(axis=0).astype(str)

print(Gasification)

latex_str = bold_total_row(format_latex(Gasification, 'Incident Heat Flux (kW/m$^2$)'))
with open(str(base_dir) + '/Cone/Gasification.tex', 'w') as f:
    f.write(latex_str)



# ------------------------------------
#region set plot style
# ------------------------------------

def set_plot_style():
    plt.rcParams.update({
        'figure.dpi': 150,
        'savefig.dpi': 300,
        'axes.grid': False,
        'grid.alpha': 0.2,
        'lines.linewidth': 1.5,
        'axes.labelsize': 12,
        'axes.titlesize': 12,
        'legend.fontsize': 10,        
        'xtick.direction': 'in',
        'ytick.direction': 'in',
    })

set_plot_style()



# ------------------------------------
#region functions
# ------------------------------------
def get_cone_grain_series_key(path):
    stem = re.sub(r'_[Rr]\d+$', '', path.stem)

    if 'perpendicular' in stem.lower() or 'parallel' in stem.lower():
        return stem

    return stem + '_Perpendicular'


def get_cone_grain_paths(series_name):
    return [p for p in Cone_Data if get_cone_grain_series_key(p) == series_name]


def get_grain_linestyle_from_name(name):
    if 'perpendicular' in name.lower():
        return '--'
    return '-'

def average_cone_series(series_name: str, exclude: Optional[Union[str, List[str]]] = None, exclude_individual: Optional[Union[str, List[str]]] = None, include_grain_variants: bool = False) -> pd.DataFrame:
    """Calculate average mass and HRR for a test series.
    Args:
        series_name: Name of the test series to search for
        exclude: String or list of strings to exclude entire groups (partial path matching)
        exclude_individual: String or list of strings to exclude individual experiments (e.g., "R1", "r2")
    """

    if include_grain_variants:
        paths = list(DATA_DIR.glob(f"*/*{series_name}*_[rR]*.csv"))
    else:
        paths = list(DATA_DIR.glob(f"*/*{series_name}_[rR]*.csv"))
    paths = [p for p in paths if "TEMPLATE" not in str(p)]
    paths = [p for p in paths if p in Cone_Data]

    # Apply institution exclusions
    if exclude is not None:
        if not isinstance(exclude, list):
            exclude = [exclude]  # Convert single string to list
        
        for excl in exclude:
            paths = [p for p in paths if excl not in str(p)]

    # Apply individual experiment exclusions
    if exclude_individual is not None:
        if not isinstance(exclude_individual, list):
            exclude_individual = [exclude_individual]
        
        for excl in exclude_individual:
            # Match full experiment name in the file stem
            paths = [p for p in paths if excl not in p.stem]


    Dataframes = []
    if len(paths) == 0:
        raise Exception((f"No files found for series {series_name}", "red"))

    # Read data

    for i, path in enumerate(paths):
        df_raw = pd.read_csv(path)

        t_floor = df_raw["Time (s)"].iloc[0]
        t_ceil = df_raw["Time (s)"].iloc[-1]
        # Guard against NaN or empty time columns
        if pd.isna(t_floor) or pd.isna(t_ceil) or t_ceil <= t_floor:
            print(f"WARNING: Skipping {path} — invalid time range ({t_floor} to {t_ceil})")
            continue
        t_floor = np.ceil(t_floor) 
        t_ceil = np.floor(t_ceil) 

        InterpT = np.arange(t_floor, t_ceil+1, 1)
        length = len(InterpT)
        df_interp = pd.DataFrame(index=range(length))
        for columns in df_raw.columns[:]:
            df_interp[columns] = np.interp(
                InterpT, df_raw["Time (s)"], df_raw[columns]
            )
        #interpolation
        Dataframes.append(df_interp)

    merged_df = Dataframes[0]
    for df in Dataframes[1:]:
        merged_df = pd.merge(
            merged_df,
            df,
            on="Time (s)",
            how="outer",
            suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}"),
        )
  
    merged_df.rename(columns={'HRR (kW/m2)': "HRR (kW/m2) 1"}, inplace=True)
    merged_df.rename(columns={'Mass (g)': "Mass (g) 1"}, inplace=True)

    #average
    time_cols = merged_df.filter(regex=r'^Time \(s\)').columns
    mass_cols = merged_df.filter(regex=r'^Mass \(g\)').columns
    HRR_cols = merged_df.filter(regex=r'^HRR \(kW/m2\)').columns
    df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})
    n=2
    sum = merged_df[HRR_cols].rolling(2*n+1, min_periods=1,center=True).sum().sum(axis=1)
    cnt = merged_df[HRR_cols].rolling(2*n+1, min_periods=1,center=True).count().sum(axis=1)
    df_average['HRR (kW/m2)'] = sum / cnt  # Series: mean of all non-NaN values in rows i-2..i+2 across all columns

    diff = merged_df[HRR_cols].sub(df_average['HRR (kW/m2)'], axis=0)**2
    sum_diff = diff.rolling(2*n+1, min_periods=1,center=True).sum().sum(axis=1)
    df_average['unc HRR (kW/m2)'] = np.sqrt(sum_diff/(cnt*(cnt-1)))

    return df_average

def average_cone_grain_series(series_name: str, exclude: Optional[Union[str, List[str]]] = None, exclude_individual: Optional[Union[str, List[str]]] = None) -> pd.DataFrame:
    paths = get_cone_grain_paths(series_name)
    paths = [p for p in paths if "TEMPLATE" not in str(p)]

    # Apply institution exclusions
    if exclude is not None:
        if not isinstance(exclude, list):
            exclude = [exclude]

        for excl in exclude:
            paths = [p for p in paths if excl not in str(p)]

    # Apply individual experiment exclusions
    if exclude_individual is not None:
        if not isinstance(exclude_individual, list):
            exclude_individual = [exclude_individual]

        for excl in exclude_individual:
            paths = [p for p in paths if excl not in p.stem]

    Dataframes = []
    if len(paths) == 0:
        raise Exception((f"No files found for series {series_name}", "red"))

    for path in paths:
        df_raw = pd.read_csv(path)

        t_floor = df_raw["Time (s)"].iloc[0]
        t_ceil = df_raw["Time (s)"].iloc[-1]

        if pd.isna(t_floor) or pd.isna(t_ceil) or t_ceil <= t_floor:
            print(f"WARNING: Skipping {path} — invalid time range ({t_floor} to {t_ceil})")
            continue

        t_floor = np.ceil(t_floor)
        t_ceil = np.floor(t_ceil)

        InterpT = np.arange(t_floor, t_ceil + 1, 1)
        df_interp = pd.DataFrame(index=range(len(InterpT)))

        for column in df_raw.columns:
            df_interp[column] = np.interp(InterpT, df_raw["Time (s)"], df_raw[column])

        Dataframes.append(df_interp)

    merged_df = Dataframes[0]
    for df in Dataframes[1:]:
        merged_df = pd.merge(
            merged_df,
            df,
            on="Time (s)",
            how="outer",
            suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}"),
        )

    merged_df.rename(columns={'HRR (kW/m2)': "HRR (kW/m2) 1"}, inplace=True)

    HRR_cols = merged_df.filter(regex=r'^HRR \(kW/m2\)').columns

    df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})

    n = 2
    sum_hrr = merged_df[HRR_cols].rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)
    cnt_hrr = merged_df[HRR_cols].rolling(2*n+1, min_periods=1, center=True).count().sum(axis=1)

    df_average['HRR (kW/m2)'] = sum_hrr / cnt_hrr

    diff = merged_df[HRR_cols].sub(df_average['HRR (kW/m2)'], axis=0)**2
    sum_diff = diff.rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)

    df_average['unc HRR (kW/m2)'] = np.sqrt(sum_diff/(cnt_hrr*(cnt_hrr-1)))

    return df_average

def average_cone_paths(paths):
    """Calculate average HRR and its standard error for a supplied list of Cone paths."""

    Dataframes = []

    for path in paths:
        df_raw = pd.read_csv(path)

        t_floor = np.ceil(df_raw["Time (s)"].iloc[0])
        t_ceil = np.floor(df_raw["Time (s)"].iloc[-1])

        if pd.isna(t_floor) or pd.isna(t_ceil) or t_ceil <= t_floor:
            continue

        InterpT = np.arange(t_floor, t_ceil + 1, 1)
        df_interp = pd.DataFrame(index=range(len(InterpT)))

        for column in df_raw.columns:
            df_interp[column] = np.interp(
                InterpT, df_raw["Time (s)"], df_raw[column]
            )

        Dataframes.append(df_interp)

    if len(Dataframes) == 0:
        return None

    merged_df = Dataframes[0]

    for df in Dataframes[1:]:
        merged_df = pd.merge(
            merged_df,
            df,
            on="Time (s)",
            how="outer",
            suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}")
        )

    merged_df.rename(
        columns={'HRR (kW/m2)': "HRR (kW/m2) 1"},
        inplace=True
    )

    HRR_cols = merged_df.filter(regex=r'^HRR \(kW/m2\)').columns

    df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})

    n = 2

    sum_hrr = merged_df[HRR_cols].rolling(
        2*n+1, min_periods=1, center=True
    ).sum().sum(axis=1)

    cnt_hrr = merged_df[HRR_cols].rolling(
        2*n+1, min_periods=1, center=True
    ).count().sum(axis=1)

    df_average['HRR (kW/m2)'] = sum_hrr / cnt_hrr

    diff = merged_df[HRR_cols].sub(
        df_average['HRR (kW/m2)'], axis=0
    )**2

    sum_diff = diff.rolling(
        2*n+1, min_periods=1, center=True
    ).sum().sum(axis=1)

    df_average['unc HRR (kW/m2)'] = np.sqrt(
        sum_diff / (cnt_hrr * (cnt_hrr - 1))
    )

    return df_average

def average_Gas_series(series_name: str)->pd.DataFrame:
    """Calculate average mass and MLR for a test series."""
    paths = list(DATA_DIR.glob(f"*/*{series_name}_[rR]*.csv"))
    paths = [p for p in paths if "TEMPLATE" not in str(p)]
    paths = [p for p in paths if p in Gasification_Data]
    Dataframes = []
    if len(paths) == 0:
        raise Exception((f"No files found for series {series_name}", "red"))

    # Read data
    for i, path in enumerate(paths):
        df_raw = pd.read_csv(path)

        t_floor = df_raw["Time (s)"].iloc[0]
        t_floor = np.ceil(t_floor) 
        t_ceil = df_raw["Time (s)"].iloc[-1]
        t_ceil = np.floor(t_ceil) 

        InterpT = np.arange(t_floor, t_ceil+1, 1)
        length = len(InterpT)
        df_interp = pd.DataFrame(index=range(length))
        for columns in df_raw.columns[:]:
            df_interp[columns] = np.interp(
                InterpT, df_raw["Time (s)"], df_raw[columns]
            )
        df_interp = Calculate_dm_dt(df_interp)
        Dataframes.append(df_interp)
        

    merged_df = Dataframes[0]
    for df in Dataframes[1:]:
        merged_df = pd.merge(
            merged_df,
            df,
            on="Time (s)",
            how="outer",
            suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}"),
        )
  
    merged_df.rename(columns={'Mass (g)': "Mass (g) 1"}, inplace=True)
    merged_df.rename(columns={'dm/dt': "dm/dt 1"}, inplace=True)

    #average
    time_cols = merged_df.filter(regex=r'^Time \(s\)').columns
    mass_cols = merged_df.filter(regex=r'^Mass \(g\)').columns
    dmdt_cols = merged_df.filter(regex=r'^dm/dt').columns

    df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})
    n=2
    sum = merged_df[dmdt_cols].rolling(2*n+1, min_periods=1,center=True).sum().sum(axis=1)
    cnt = merged_df[dmdt_cols].rolling(2*n+1, min_periods=1,center=True).count().sum(axis=1)
    df_average['dm/dt'] = sum / cnt  # Series: mean of all non-NaN values in rows i-2..i+2 across all columns

    diff = merged_df[dmdt_cols].sub(df_average['dm/dt'], axis=0)**2
    sum_diff = diff.rolling(2*n+1, min_periods=1,center=True).sum().sum(axis=1)
    df_average['unc dm/dt'] = np.sqrt(sum_diff.clip(lower=0)/(cnt*(cnt-1)))

    return df_average

def average_gasification_paths(paths):

    Dataframes = []

    for path in paths:
        df_raw = pd.read_csv(path)

        t_floor = np.ceil(df_raw["Time (s)"].iloc[0])
        t_ceil = np.floor(df_raw["Time (s)"].iloc[-1])

        if pd.isna(t_floor) or pd.isna(t_ceil) or t_ceil <= t_floor:
            continue

        InterpT = np.arange(t_floor, t_ceil + 1, 1)
        df_interp = pd.DataFrame(index=range(len(InterpT)))

        for column in df_raw.columns:
            df_interp[column] = np.interp(InterpT, df_raw["Time (s)"], df_raw[column])

        df_interp = Calculate_dm_dt(df_interp)

        area = get_gas_area(path)
        df_interp['MLR'] = df_interp['dm/dt'] / area

        Dataframes.append(df_interp)

    if len(Dataframes) == 0:
        return None

    merged_df = Dataframes[0]

    for df in Dataframes[1:]:
        merged_df = pd.merge(merged_df, df, on="Time (s)", how="outer", suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}"))

    merged_df.rename(columns={'MLR': 'MLR 1'}, inplace=True)

    MLR_cols = merged_df.filter(regex=r'^MLR').columns

    df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})

    n = 2
    sum_mlr = merged_df[MLR_cols].rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)
    cnt_mlr = merged_df[MLR_cols].rolling(2*n+1, min_periods=1, center=True).count().sum(axis=1)

    df_average['MLR'] = sum_mlr / cnt_mlr

    diff = merged_df[MLR_cols].sub(df_average['MLR'], axis=0)**2
    sum_diff = diff.rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)

    df_average['unc MLR'] = np.sqrt(sum_diff / (cnt_mlr * (cnt_mlr - 1)))

    return df_average

def calculate_int_HRR(df:pd.DataFrame)->pd.DataFrame:
    """Calculate integral HRR."""
    total_hrr = np.zeros(len(df))
    for i in range(1, len(df)):
        total_hrr[i] = total_hrr[i-1] + 0.5 * (df['HRR (kW/m2)'].iloc[i-1] + df['HRR (kW/m2)'].iloc[i]) * (df['Time (s)'].iloc[i] - df['Time (s)'].iloc[i-1])
    df['Int HRR'] = total_hrr
    return df


def Calculate_dm_dt(df:pd.DataFrame):
    """Calculate mass loss rate ."""
    dt = df['Time (s)'].shift(-2) - df['Time (s)'].shift(2)
    df['dm/dt'] = (df['Mass (g)'].shift(2) - df['Mass (g)'].shift(-2)) / dt
    df['dm/dt'] = df['dm/dt'].interpolate(method='linear', limit_direction='both') #avoid nan_values
    return df

def get_cone_area(path):
    institute = path.stem.split('_')[0]

    if institute in ['Aalto', 'FSRI', 'FZJ', 'UDRI', 'UQ']:
        return 0.01
    elif institute in ['FPL', 'IMT', 'TUBS', 'UMET']:
        return 0.00884

    return np.nan

def get_gas_area(path):
    institute = path.stem.split('_')[0]

    if institute in ['TIFP+UCT', 'Aalto']:
        return 0.01
    elif institute in ['TUBS']:
        return 0.00884
    elif institute in ['UMD', 'FSRI']:
        return 0.00385

    return np.nan

def get_reported_ignition_time(path):
    readme_files = list(path.parent.glob('README*'))

    if len(readme_files) == 0:
        return np.nan

    readme_path = readme_files[0]

    with open(readme_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    def normalize_header(text):
        return re.sub(r'[^a-z0-9]', '', text.lower())

    def normalize_name(text):
        text = text.replace('\\', '').replace('.csv', '').lower().strip()
        text = text.replace('-', '_')
        text = text.replace('imt_mines_ales', 'imt')

        if text.startswith('umet_mlc_'):
            text = text.replace('umet_mlc_', 'umet_cone_').replace('_r', '_hor_r')

        parts = [p for p in text.split('_') if p != 'wood']
        orientation = next((p for p in parts if p in ['parallel', 'perpendicular']), None)
        parts = [p for p in parts if p not in ['parallel', 'perpendicular']]

        if orientation is not None:
            parts.append(orientation)

        return '_'.join(parts)
    target_name = normalize_name(path.stem)

    for i, line in enumerate(lines):
        if not line.strip().startswith('|'):
            continue

        headers = [item.strip() for item in line.strip().strip('|').split('|')]
        normalized_headers = [normalize_header(header) for header in headers]

        test_name_idx = next((j for j, header in enumerate(normalized_headers) if 'testname' in header or header in ['experiment', 'experimentname', 'runlabel']), None)
        ignition_idx = next((j for j, header in enumerate(normalized_headers) if header.startswith('tign') or header.startswith('ignitiontime') or header.startswith('timetoignition')), None)

        if test_name_idx is None or ignition_idx is None:
            continue

        for row in lines[i+2:]:
            if not row.strip().startswith('|'):
                break

            values = [item.strip() for item in row.strip().strip('|').split('|')]

            if len(values) <= max(test_name_idx, ignition_idx):
                continue

            if normalize_name(values[test_name_idx]) != target_name:
                continue

            value = values[ignition_idx].strip()

            if value in ['', '-', '–', '—']:
                return np.nan

            try:
                return float(value)
            except ValueError:
                return np.nan

    return np.nan

for path in Cone_Data:
    reported_ignition = get_reported_ignition_time(path)
    # print(path.stem, reported_ignition)

def get_reported_initial_mass(path):
    readme_files = list(path.parent.glob('README*'))

    if len(readme_files) == 0:
        return np.nan

    readme_path = readme_files[0]

    with open(readme_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    def normalize_header(text):
        return re.sub(r'[^a-z0-9]', '', text.lower())

    def normalize_name(text):
        text = text.replace('\\', '').replace('.csv', '').lower().strip()
        text = text.replace('-', '_')
        text = text.replace('imt_mines_ales', 'imt')

        if text.startswith('umet_mlc_'):
            text = text.replace('umet_mlc_', 'umet_cone_').replace('_r', '_hor_r')

        parts = [p for p in text.split('_') if p != 'wood']
        orientation = next((p for p in parts if p in ['parallel', 'perpendicular']), None)
        parts = [p for p in parts if p not in ['parallel', 'perpendicular']]

        if orientation is not None:
            parts.append(orientation)

        return '_'.join(parts)

    target_name = normalize_name(path.stem)

    for i, line in enumerate(lines):
        if not line.strip().startswith('|'):
            continue

        headers = [item.strip() for item in line.strip().strip('|').split('|')]
        normalized_headers = [normalize_header(header) for header in headers]

        test_name_idx = next((j for j, header in enumerate(normalized_headers) if
                              'testname' in header or 'filetestname' in header or 'runlabel' in header), None)
        mass_idx = next((j for j, header in enumerate(normalized_headers) if
                         header.startswith('initialmass') or header.startswith(
                             'initialsamplemass') or header == 'massg'), None)

        if test_name_idx is None or mass_idx is None:
            continue

        for row in lines[i+2:]:
            if not row.strip().startswith('|'):
                break

            values = [item.strip() for item in row.strip().strip('|').split('|')]

            if len(values) <= max(test_name_idx, mass_idx):
                continue

            if normalize_name(values[test_name_idx]) != target_name:
                continue

            value = values[mass_idx].strip()

            if value in ['', '-', '–', '—']:
                return np.nan

            try:
                return float(value)
            except ValueError:
                return np.nan

    return np.nan

for path in Cone_Data:
    reported_initial_mass = get_reported_initial_mass(path)
    # print(path.stem, reported_initial_mass)

# Reported initial mass definitions:
# Aalto (Pekin): Wood specimen only, measured before placing it in the sample holder.
# FPL (Orpington): Not explicitly defined in the README.
# FSRI (Rouen): Not explicitly defined in the README.
# FZJ (Saxony): Not explicitly defined in the README. Initial sample mass is labelled as mg in the README table, but the reported values are evidently in g.
# IMT (Cayuga): Not explicitly defined in the README.
# TUBS (Crested): Not explicitly defined in the README.
# UDRI (Shetland): Initial sample mass includes the wood sample and aluminium foil.
# UMET (Mallard): Not explicitly defined in the README.
# UQ (Hardhead): Initial sample mass corresponds to the timber block itself, weighed before the experiment.

def read_cone_data(path):
    df = pd.read_csv(path)
    # FZJ is the only institution reporting the mass signal as a change relative to the initial mass.
    # Their Mass (g) therefore starts at zero and becomes negative during mass loss.

    # Add the reported initial sample mass to reconstruct the absolute mass used by the other institutions.
    if path.stem.split('_')[0] == 'FZJ':
        reported_initial_mass = get_reported_initial_mass(path)

        if pd.notna(reported_initial_mass):
            df['Mass (g)'] = df['Mass (g)'] + reported_initial_mass
        else:
            print(f'WARNING: Reported initial mass not found for {path.stem}')

    return df


for path in Cone_Data:
    reported_initial_mass = get_reported_initial_mass(path)
    # print(path.stem, reported_initial_mass)


# =============================================================================
# Reported versus measured initial mass
# =============================================================================

mass_comparison_data = []

for path in Cone_Data:
    if "TEMPLATE" in str(path):
        continue

    df = read_cone_data(path)
    reported_initial_mass = get_reported_initial_mass(path)

    if pd.isna(reported_initial_mass):
        continue

    mass_t0 = df['Mass (g)'].iloc[0]
    mass_average = np.mean(df['Mass (g)'][1:5])

    institution = path.stem.split('_')[0]
    label, color_inst = label_def(institution)
    orientation = get_grain_orientation(path)

    mass_comparison_data.append({
        'mass_t0': mass_t0,
        'mass_average': mass_average,
        'reported_initial_mass': reported_initial_mass,
        'label': label,
        'color': color_inst,
        'orientation': orientation
    })

all_mass_values = []

for item in mass_comparison_data:
    all_mass_values.extend([
        item['mass_t0'],
        item['mass_average'],
        item['reported_initial_mass']
    ])

if all_mass_values:
    data_min = min(all_mass_values)
    data_max = max(all_mass_values)
    margin = 0.05 * (data_max - data_min)

    axis_min = data_min - margin
    axis_max = data_max + margin

    mass_configs = {
        'mass_t0': {
            'xlabel': 'Initial mass at $t = 0$ s [g]',
            'filename': 'Cone_Initial_mass_t0_vs_reported'
        },
        'mass_average': {
            'xlabel': 'Average initial mass [g]',
            'filename': 'Cone_Initial_mass_average_vs_reported'
        }
    }

    for quantity, config in mass_configs.items():

        fig_mass_compare, ax_mass_compare = plt.subplots(figsize=(6, 6))

        institution_handles = {}
        orientations_present = []

        for item in mass_comparison_data:

            if item['orientation'] not in orientations_present:
                orientations_present.append(item['orientation'])

            if item['orientation'] == 'Perpendicular':
                ax_mass_compare.scatter(item[quantity], item['reported_initial_mass'], facecolors='none',
                                        edgecolors=item['color'], marker='^', s=70, linewidths=1.5)
            else:
                ax_mass_compare.scatter(item[quantity], item['reported_initial_mass'], color=item['color'],
                                        marker='x', s=70)

            institution_handles[item['label']] = plt.Line2D([0], [0], color=item['color'], marker='o',
                                                             linestyle='None', label=item['label'])

        ax_mass_compare.plot([axis_min, axis_max], [axis_min, axis_max], 'k--', linewidth=1)

        ax_mass_compare.set_xlim(axis_min, axis_max)
        ax_mass_compare.set_ylim(axis_min, axis_max)

        ax_mass_compare.set_xlabel(config['xlabel'])
        ax_mass_compare.set_ylabel('Reported initial mass [g]')

        if institution_handles:
            legend1 = ax_mass_compare.legend(institution_handles.values(), institution_handles.keys(),
                                             loc='upper left', framealpha=0.25)
            ax_mass_compare.add_artist(legend1)

        orientation_handles = []

        if 'Parallel' in orientations_present:
            orientation_handles.append(plt.Line2D([0], [0], color='black', marker='x', linestyle='None',
                                                   label='Parallel'))

        if 'Perpendicular' in orientations_present:
            orientation_handles.append(plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none',
                                                   linestyle='None', label='Perpendicular'))

        if orientation_handles:
            ax_mass_compare.legend(handles=orientation_handles, loc='lower right', framealpha=0.25)

        fig_mass_compare.tight_layout()
        fig_mass_compare.savefig(str(base_dir) + f"/Cone/{config['filename']}.{ex}")
        plt.close(fig_mass_compare)

# Comment on outliers:
# Aalto (Pekin): Cone reported initial mass slightly higher compared to mass measured before inserting sample into holder likely due to thermocouples.
# FSRI (Rouen): Two measurements contain unphysically large spike in mass within the first 3 seconds
# FZJ (Saxony): Two measurements contain significant increase in mass within the first 10s seconds



# =============================================================================
# Reported versus calculated ignition time
# =============================================================================

fig_ign_compare, ax_ign_compare = plt.subplots(figsize=(6, 6))

institution_handles = {}
orientations_present = []
all_values = []

for path in Cone_Data:
    if "TEMPLATE" in str(path):
        continue
    if 'UMET' in str(path):
        continue
    if 'IMT_Wood_Cone_25kW_hor_R2' in path.stem:
        continue
    if 'IMT_Wood_Cone_25kW_hor_R5' in path.stem:
        continue

    df = pd.read_csv(path)

    if not (df['HRR (kW/m2)'] >= 24).any():
        continue

    ignition_index = df[df['HRR (kW/m2)'] >= 24].index[0]
    ignition_time_calculated = df['Time (s)'].iloc[ignition_index]
    ignition_time_reported = get_reported_ignition_time(path)

    if pd.isna(ignition_time_reported):
        continue

    institution = path.stem.split('_')[0]
    label, color_inst = label_def(institution)
    orientation = get_grain_orientation(path)

    if orientation not in orientations_present:
        orientations_present.append(orientation)

    if orientation == 'Perpendicular':
        ax_ign_compare.scatter(ignition_time_calculated, ignition_time_reported, facecolors='none', edgecolors=color_inst, marker='^', s=70, linewidths=1.5)
    else:
        ax_ign_compare.scatter(ignition_time_calculated, ignition_time_reported, color=color_inst, marker='x', s=70)

    institution_handles[label] = plt.Line2D([0], [0], color=color_inst, marker='o', linestyle='None', label=label)

    all_values.extend([ignition_time_calculated, ignition_time_reported])

if all_values:
    axis_min = 0
    axis_max = 1.05 * max(all_values)

    ax_ign_compare.plot([axis_min, axis_max], [axis_min, axis_max], 'k--', linewidth=1)

    ax_ign_compare.set_xlim(axis_min, axis_max)
    ax_ign_compare.set_ylim(axis_min, axis_max)

ax_ign_compare.set_xlabel('Calculated time to ignition [s]')
ax_ign_compare.set_ylabel('Reported time to ignition [s]')

if institution_handles:
    legend1 = ax_ign_compare.legend(institution_handles.values(), institution_handles.keys(), loc='upper left', framealpha=0.25)
    ax_ign_compare.add_artist(legend1)

orientation_handles = []

if 'Parallel' in orientations_present:
    orientation_handles.append(plt.Line2D([0], [0], color='black', marker='x', linestyle='None', label='Parallel'))

if 'Perpendicular' in orientations_present:
    orientation_handles.append(plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none', linestyle='None', label='Perpendicular'))

if orientation_handles:
    ax_ign_compare.legend(handles=orientation_handles, loc='lower right', framealpha=0.25)

fig_ign_compare.tight_layout()
fig_ign_compare.savefig(str(base_dir) + f'/Cone/Cone_Ignition_time_calculated_vs_reported.{ex}')
plt.close(fig_ign_compare)

# ------------------------------------
#region Cone plots
# ------------------------------------
# Mass and HRR plots for all unique atmospheres and heating rates
cone_individual_xlim = {
    '30kW': 3000,
    '60kW': 3000,
}

for series in unique_conditions_cone_material:
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    fig2, ax2 = plt.subplots(figsize=(6, 4))

    parts = series.split('_')
    material, dev, flux, orient = parts[:4]

    Cone_subset_paths = [p for p in Cone_Data
                         if f"{material}_" in p.name and f"_{flux}_{orient}_" in p.name]

    # Mallard with mass loss cone should be plotted on top of other data, otherwise not visible
    plot_paths = sorted(
        Cone_subset_paths,
        key=lambda p: 0 if p.stem.split('_')[0] == 'UMET' else 0
    )

    orientation_handles = {
        'Parallel': plt.Line2D([0], [0], color='black', linestyle='-'),
        'Perpendicular': plt.Line2D([0], [0], color='black', linestyle=(0, (1, 2)))
    }

    institution_handles = {}
    for path in Cone_subset_paths:
        label, color = label_def(path.stem.split('_')[0])
        institution_handles[label] = plt.Line2D([0], [0],
                                                color=color,
                                                linestyle='-')

    for path in plot_paths:
        df_raw = pd.read_csv(path)
        df = df_raw

        label, color = label_def(path.stem.split('_')[0])

        grain_orientation = get_grain_orientation(path)
        linestyle = '-' if grain_orientation == 'Parallel' else (0, (1, 2))

        # Skip MLR plot if mass data contain NaN or Inf
        if np.isfinite(df['Mass (g)']).all():
            ax1.plot(df['Time (s)'],
                     savgol_filter((-1) * np.gradient(df['Mass (g)'],
                                                      df['Time (s)']), 53, 3),
                     linestyle=linestyle,
                     color=color)
        else:
            print(f"WARNING: MLR not plotted for {path.name} - mass data contain NaN or Inf.")

        if path.stem.split('_')[0] == 'UMET':
            zorder = 6
        else:
            zorder = 5

        ax2.plot(df['Time (s)'],
                 df['HRR (kW/m2)'],
                 linestyle=linestyle,
                 color=color,
                 zorder=zorder)

    ax1.set_ylim(bottom=0)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Mass loss rate [g/s]')
    fig1.tight_layout()

    legend1 = ax1.legend(orientation_handles.values(),
                         orientation_handles.keys(),
                         loc='upper right')

    ax1.add_artist(legend1)

    ax1.legend(institution_handles.values(),
               institution_handles.keys(),
               loc='center right')

    ax2.set_ylim(bottom=0)
    ax2.set_xlabel('Time [s]')
    ax2.set_ylabel('HRR [kW/m$^2$]')
    if flux in cone_individual_xlim:
        ax2.set_xlim(-50, cone_individual_xlim[flux])
    fig2.tight_layout()

    legend2 = ax2.legend(orientation_handles.values(),
                         orientation_handles.keys(),
                         loc='upper right')

    ax2.add_artist(legend2)

    ax2.legend(institution_handles.values(),
               institution_handles.keys(),
               loc='center right')

    fig1.savefig(str(base_dir) + '/Cone/Cone_{}_{}_{}_Mass.{}'.format(material, flux, orient, ex))

    fig2.savefig(str(base_dir) + '/Cone/Cone_{}_{}_{}_HRR.{}'.format(material, flux, orient, ex))

    #plt.show()
  
    plt.close(fig1)
    plt.close(fig2)



# plot average per Cone_set (unique institutions, unique material, unique conditions)
# and print a table with values of interest
Average_values = pd.DataFrame({
    'set': Cone_sets,
    'Duck':[label_def(t.split('_')[0])[0] for t in Cone_sets],
    'conditions':[t.split('_')[3:] for t in Cone_sets],
})
for idx,set in enumerate(Cone_sets):
    fig, ax_HRR = plt.subplots(figsize=(6, 4))
    ax_rate = ax_HRR.twinx()
    df_average = average_cone_series(set)

    Duck, color = label_def(set.split('_')[0])
    Conditions = '_'.join(set.split('_')[2:])

    # plot average
    # Plot mass (left y-axis)
    ax_HRR.plot(df_average['Time (s)'], df_average['HRR (kW/m2)'],
                        label='HRR', color='limegreen')
    ax_HRR.fill_between(df_average['Time (s)'], 
                         df_average['HRR (kW/m2)']-2*df_average['unc HRR (kW/m2)'],
                         df_average['HRR (kW/m2)']+2*df_average['unc HRR (kW/m2)'],
                         color='limegreen', alpha = 0.3)

    # Plot mass loss rate (right y-axis, dashed)
    # ax_rate.plot(df_average['Temperature (K)'], df_average['MLR (1/s)'],
    #                     label='d(m/m$_0$)/dt', color='red', alpha=0.9)

    # ax_rate.fill_between(df_average['Temperature (K)'], 
    #                     df_average['MLR (1/s)']-2*df_average['unc MLR (1/s)'],
    #                     df_average['MLR (1/s)']+2*df_average['unc MLR (1/s)'],
    #                     color='red', alpha=0.3)


    #plot individual
    paths_CONE_set = list(DATA_DIR.glob(f"*/{set}_[rR]*.csv"))
    ignition_time_calculated_list = []
    ignition_time_reported_list = []
    HOC_list = []

    for path in paths_CONE_set:
        df_raw = pd.read_csv(path)
        df = calculate_int_HRR(df_raw)

        ignition_index = df[df['HRR (kW/m2)'] >= 24].index[0]
        ignition_time_calculated = df["Time (s)"].iloc[ignition_index]
        ignition_time_reported = get_reported_ignition_time(path)
        m0 = np.mean(df["Mass (g)"][1:5])
        index_start = df[df['HRR (kW/m2)'] >= 24].index[0]
        index_end = df[df['HRR (kW/m2)'] >= 24].index[-1]
        A_surf = get_cone_area(path)

        HOC = A_surf*(df['Int HRR'][index_end]-df['Int HRR'][index_start])/(df['Mass (g)'][index_start]-df['Mass (g)'][index_end])

        ignition_time_calculated_list.append(ignition_time_calculated)
        ignition_time_reported_list.append(ignition_time_reported)
        HOC_list.append(HOC)

        ax_HRR.plot(df['Time (s)'], df['HRR (kW/m2)'], '-', color='black', linewidth=0.2)

    Average_values.at[idx, 'ignition time calculated'] = np.mean(ignition_time_calculated_list)
    Average_values.at[idx, 'std ignition time calculated'] = np.std(ignition_time_calculated_list, ddof=1)

    reported = np.array(ignition_time_reported_list, dtype=float)
    reported = reported[~np.isnan(reported)]

    Average_values.at[idx, 'ignition time reported'] = np.mean(reported) if len(reported) > 0 else np.nan
    Average_values.at[idx, 'std ignition time reported'] = np.std(reported, ddof=1) if len(reported) > 1 else np.nan
    Average_values.at[idx, 'HOC'] = np.mean(HOC_list)
    Average_values.at[idx, 'std HOC'] = np.std(HOC_list, ddof=1)

    # Set lower limits of both y-axes to 0
    ax_HRR.set_ylim(bottom=0)
    

    # Axes labels
    ax_HRR.set_xlabel('Time [s]')
    ax_HRR.set_ylabel('HRR [kW/m2]')

        # Figure title
    plt.title(Duck+"\n"+Conditions)

    # Legend
    fig.legend()

    fig.tight_layout()
    plt.savefig(str(base_dir) + f'/Cone/Average/{set}.{ex}')
    plt.close(fig)
Average_values.drop('set',axis=1)
print(Average_values)



# Create LaTeX file for appendix: individual laboratory HRR plots from Cone/Average
average_dir = base_dir / 'Cone' / 'Average'
files = sorted(average_dir.glob('*.pdf'))

lines = []

for flux in cone_flux:
    flux_files = [p for p in files if f'_{flux}_' in p.stem]
    if not flux_files:
        continue

    lines.append(rf'\subsubsection{{External heat flux: {flux.replace("kW", "")} kW/m$^2$}}')

    for i, path in enumerate(flux_files):
        lines += [
            r'\begin{minipage}{0.48\textwidth}',
            rf'\includegraphics[width=\linewidth]{{{Average_dir.as_posix()}/{path.name}}}',
            r'\end{minipage}',
            r'\hfill' if i % 2 == 0 else r'\par\noindent'
        ]

    lines.append(r'\vspace{0.3cm}')

(base_dir / 'Cone' / 'Cone_Appendix_Average_HRR.tex').write_text('\n'.join(lines))




# Average plot for Mass and mass loss rate (averaging over different institutes)
color = cone_color
fig1, ax1 = plt.subplots(figsize=(6, 4))
average_data = {}

for series in [f'Cone_{flux}_hor' for flux in cone_flux]:
#for series in ['Cone_30kW_hor','Cone_50kW_hor','Cone_60kW_hor']:
    parts = series.split('_')
    flux, orient  = parts[1:]
    for subset in [item for item in Cone_sets if series in item]:
        paths = list(DATA_DIR.glob(f"*/{subset}_[rR]*.csv"))
        for i, path in enumerate(paths):
            df = pd.read_csv(path)
            df = calculate_int_HRR(df)
            # ax1.plot(df['Time (s)'], df['HRR (kW/m2)'], '-', color = color[flux], alpha=0.2, linewidth = 0.1, zorder=5)
    # Excluded data:
    # UMET: HRR determined from mass loss cone, not from oxygen consumption
    # IMT_Wood_Cone_25 kW_hor_R2, IMT_Wood_Cone_25 kW_hor_R5: IMT submitted 5 dattasets at 25 kW. These two have significantly different ignition times, which makes the average not realistic if we include them. 
    df_average = average_cone_series(series, ['UMET'], ['IMT_Wood_Cone_25kW_hor_R2', 'IMT_Wood_Cone_25kW_hor_R5'],
                                 include_grain_variants=True)
    average_data[series] = df_average[['Time (s)', 'HRR (kW/m2)']].copy()
    ax1.plot(df_average['Time (s)'], df_average['HRR (kW/m2)'], label = flux + '/m$^2$', color = color[flux], zorder = 2)
    ax1.fill_between(df_average['Time (s)'], 
                    df_average['HRR (kW/m2)']-2*df_average['unc HRR (kW/m2)'],
                    df_average['HRR (kW/m2)']+2*df_average['unc HRR (kW/m2)'],
                    color=color[flux], alpha = 0.3, zorder=3)

ax1.set_ylim(bottom=0,top=250)
ax1.set_xlim(-50, 2500)
ax1.set_xlabel('Time [s]')
ax1.set_ylabel('HRR [kW/m$^2$]')
fig1.tight_layout()
ax1.legend()

fig1.savefig(str(base_dir) + '/Cone/Cone_Average_HRR.{}'.format(ex))


for series, df_data in average_data.items():
    df_data.to_csv(str(base_dir) + '/Cone/Cone_Average_{}.csv'.format(series), index=False)


plt.close(fig1)

# Initial density versus heat of combustion for individual Cone measurements

volume = 10 * 10 * 2.54
marker_map = {'Parallel': 'o', 'Perpendicular': '^'}

density_hoc_results = []

for flux in cone_flux:
    series = f'Cone_{flux}_hor'
    paths = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
    paths = [p for p in paths if "TEMPLATE" not in str(p)]
    paths = [p for p in paths if p in Cone_Data]
    paths = [p for p in paths if 'UMET' not in str(p)]
    # paths = [p for p in paths if 'UQ' not in str(p)]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

    for path in paths:
        df_raw = pd.read_csv(path)

        if not (df_raw['HRR (kW/m2)'] >= 24).any():
            continue

        df = calculate_int_HRR(df_raw)

        index_start = df[df['HRR (kW/m2)'] >= 24].index[0]
        index_end = df[df['HRR (kW/m2)'] >= 24].index[-1]

        A_surf = get_cone_area(path)

        HOC = A_surf * (df['Int HRR'][index_end] - df['Int HRR'][index_start]) / (df['Mass (g)'][index_start] - df['Mass (g)'][index_end])

        # Reported initial mass is preferred because it is not affected by initial load-cell noise
        # and is more likely to represent the specimen mass independently of thermocouples, wrapping, or other setup components.
        # m0 = np.mean(df["Mass (g)"][1:5])
        m0 = get_reported_initial_mass(path)
        if pd.isna(m0):
            m0 = np.mean(df["Mass (g)"][1:5])

        density = m0 / volume
        label, color_inst = label_def(path.stem.split('_')[0])
        orientation = get_grain_orientation(path)

        density_hoc_results.append({
            'flux': flux,
            'density': density,
            'HOC': HOC,
            'mass': m0,
            'label': label,
            'color': color_inst,
            'orientation': orientation
        })

density_values = [item['density'] for item in density_hoc_results]
hoc_values = [item['HOC'] for item in density_hoc_results]

density_margin = 0.05 * (max(density_values) - min(density_values))
hoc_margin = 0.05 * (max(hoc_values) - min(hoc_values))

density_xlim = (min(density_values) - density_margin, max(density_values) + density_margin)
hoc_ylim = (min(hoc_values) - hoc_margin, max(hoc_values) + hoc_margin)

institution_legend_loc = {
    '30kW': 'upper left',
    '60kW': 'lower right'
}

orientation_legend_loc = {
    '25kW': 'lower center'
}

annotation_positions = {
    '30kW': {
        'min': ((12, 12), 'left', 'bottom')
    },
    '50kW': {
        'min': ((-12, -12), 'right', 'top'),
        'max': ((-12, -12), 'right', 'top')
    },
    '60kW': {
        'max': ((-12, -12), 'right', 'top')
    }
}

default_annotation_positions = {
    'min': ((12, -16), 'left', 'top'),
    'max': ((12, 10), 'left', 'bottom')
}

for flux in cone_flux:

    fig_hoc, ax_hoc = plt.subplots(figsize=(6, 4))
    institution_handles = {}
    orientations_present = []

    flux_results = [item for item in density_hoc_results if item['flux'] == flux]

    for item in flux_results:

        if item['orientation'] not in orientations_present:
            orientations_present.append(item['orientation'])

        if item['orientation'] == 'Perpendicular':
            ax_hoc.scatter(item['density'], item['HOC'], facecolors='none', edgecolors=item['color'], marker='^', s=70, linewidths=1.5)
        else:
            ax_hoc.scatter(item['density'], item['HOC'], color=item['color'], marker='o', s=70)

        institution_handles[item['label']] = plt.Line2D([0], [0], color=item['color'], marker='o', linestyle='None', label=item['label'])

    if flux_results:
        min_point = min(flux_results, key=lambda x: x['density'])
        max_point = max(flux_results, key=lambda x: x['density'])

        for point_name, point in [('min', min_point), ('max', max_point)]:
            position = annotation_positions.get(flux, {}).get(point_name, default_annotation_positions[point_name])
            offset, ha, va = position

            ax_hoc.annotate(f"{point['mass']:.0f} g", (point['density'], point['HOC']), xytext=offset, textcoords='offset points', ha=ha, va=va, fontsize=9, arrowprops=dict(arrowstyle='->', linewidth=0.8))

    ax_hoc.set_xlabel('Initial density [g/cm$^3$]')
    ax_hoc.set_ylabel('Heat of combustion [kJ/g]')
    ax_hoc.set_title(f'{flux}/m$^2$')
    ax_hoc.set_xlim(density_xlim)
    ax_hoc.set_ylim(hoc_ylim)

    legend1 = ax_hoc.legend(institution_handles.values(), institution_handles.keys(), loc=institution_legend_loc.get(flux, 'upper right'), framealpha=0.25)
    ax_hoc.add_artist(legend1)

    orientation_handles = []
    orientation_labels = []

    if 'Parallel' in orientations_present:
        orientation_handles.append(plt.Line2D([0], [0], color='black', marker='o', linestyle='None'))
        orientation_labels.append('Parallel')

    if 'Perpendicular' in orientations_present:
        orientation_handles.append(plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none', linestyle='None'))
        orientation_labels.append('Perpendicular')

    ax_hoc.legend(orientation_handles, orientation_labels, loc=orientation_legend_loc.get(flux, 'upper center'), framealpha=0.25)

    fig_hoc.tight_layout()
    fig_hoc.savefig(str(base_dir) + f'/Cone/Cone_Density_vs_HOC_{flux}.{ex}')
    plt.close(fig_hoc)


# Initial density versus ignition time for individual Cone measurements

volume = 10 * 10 * 2.54
marker_map = {'Parallel': 'o', 'Perpendicular': '^'}

density_ignition_results = []

for flux in cone_flux:
    series = f'Cone_{flux}_hor'
    paths = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
    paths = [p for p in paths if "TEMPLATE" not in str(p)]
    paths = [p for p in paths if p in Cone_Data]
    paths = [p for p in paths if 'UMET' not in str(p)]
    # paths = [p for p in paths if 'UQ' not in str(p)]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

    for path in paths:
        df = pd.read_csv(path)

        # Reported initial mass is preferred because it is not affected by initial load-cell noise
        # and is more likely to represent the specimen mass independently of thermocouples, wrapping, or other setup components.
        # m0 = np.mean(df["Mass (g)"][1:5])
        m0 = get_reported_initial_mass(path)
        if pd.isna(m0):
            m0 = np.mean(df["Mass (g)"][1:5])

        density = m0 / volume
        label, color_inst = label_def(path.stem.split('_')[0])
        orientation = get_grain_orientation(path)

        ignition_time_calculated = np.nan
        if (df['HRR (kW/m2)'] >= 24).any():
            ignition_index = df[df['HRR (kW/m2)'] >= 24].index[0]
            ignition_time_calculated = df["Time (s)"].iloc[ignition_index]

        ignition_time_reported = get_reported_ignition_time(path)

        density_ignition_results.append({
            'flux': flux,
            'density': density,
            'mass': m0,
            'ignition_calculated': ignition_time_calculated,
            'ignition_reported': ignition_time_reported,
            'label': label,
            'color': color_inst,
            'orientation': orientation
        })

density_values = [item['density'] for item in density_ignition_results]

density_margin = 0.05 * (max(density_values) - min(density_values))
density_xlim = (min(density_values) - density_margin, max(density_values) + density_margin)

institution_legend_loc = {
    '30kW': 'lower right',
    '60kW': 'upper left'
}

orientation_legend_loc = {
    '25kW': 'lower center',
    '45kW': 'upper left',
    '60kW': 'lower left',
    '75kW': 'upper left'
}

annotation_positions = {
    '25kW': {
        'min': ((-12, -12), 'right', 'top')
    },
    '50kW': {
        'min': ((-12, -12), 'right', 'top')
    },
    '60kW': {
        'max': ((-12, -12), 'right', 'top')
    },
    '75kW': {
        'min': ((-12, 12), 'right', 'bottom')
    }
}

default_annotation_positions = {
    'min': ((12, -16), 'left', 'top'),
    'max': ((12, 10), 'left', 'bottom')
}

for flux in cone_flux:

    fig_density_calculated, ax_density_calculated = plt.subplots(figsize=(6, 4))
    fig_density_reported, ax_density_reported = plt.subplots(figsize=(6, 4))

    institution_handles_calculated = {}
    institution_handles_reported = {}
    orientations_present_calculated = []
    orientations_present_reported = []

    flux_results = [item for item in density_ignition_results if item['flux'] == flux]

    calculated_results = [item for item in flux_results if pd.notna(item['ignition_calculated'])]
    reported_results = [item for item in flux_results if pd.notna(item['ignition_reported'])]

    for item in calculated_results:
        if item['orientation'] not in orientations_present_calculated:
            orientations_present_calculated.append(item['orientation'])

        if item['orientation'] == 'Perpendicular':
            ax_density_calculated.scatter(item['density'], item['ignition_calculated'], facecolors='none', edgecolors=item['color'], marker='^', s=70, linewidths=1.5)
        else:
            ax_density_calculated.scatter(item['density'], item['ignition_calculated'], color=item['color'], marker='o', s=70)

        institution_handles_calculated[item['label']] = plt.Line2D([0], [0], color=item['color'], marker='o', linestyle='None', label=item['label'])

    for item in reported_results:
        if item['orientation'] not in orientations_present_reported:
            orientations_present_reported.append(item['orientation'])

        if item['orientation'] == 'Perpendicular':
            ax_density_reported.scatter(item['density'], item['ignition_reported'], facecolors='none', edgecolors=item['color'], marker='^', s=70, linewidths=1.5)
        else:
            ax_density_reported.scatter(item['density'], item['ignition_reported'], color=item['color'], marker='o', s=70)

        institution_handles_reported[item['label']] = plt.Line2D([0], [0], color=item['color'], marker='o', linestyle='None', label=item['label'])

    for ax, results, quantity in [
        (ax_density_calculated, calculated_results, 'ignition_calculated'),
        (ax_density_reported, reported_results, 'ignition_reported')
    ]:
        if results:
            min_point = min(results, key=lambda x: x['density'])
            max_point = max(results, key=lambda x: x['density'])

            for point_name, point in [('min', min_point), ('max', max_point)]:
                offset, ha, va = annotation_positions.get(flux, {}).get(point_name, default_annotation_positions[point_name])
                ax.annotate(f"{point['mass']:.0f} g", (point['density'], point[quantity]), xytext=offset, textcoords='offset points', ha=ha, va=va, fontsize=9, arrowprops=dict(arrowstyle='->', linewidth=0.8))

    ax_density_calculated.set_xlabel('Initial density [g/cm$^3$]')
    ax_density_calculated.set_ylabel('Calculated time to ignition [s]')
    ax_density_calculated.set_title(f'{flux}/m$^2$')
    ax_density_calculated.set_xlim(density_xlim)
    ax_density_calculated.xaxis.set_major_locator(plt.MultipleLocator(0.05))
    ax_density_calculated.xaxis.set_major_formatter(plt.FormatStrFormatter('%.2f'))

    ax_density_reported.set_xlabel('Initial density [g/cm$^3$]')
    ax_density_reported.set_ylabel('Reported time to ignition [s]')
    ax_density_reported.set_title(f'{flux}/m$^2$')
    ax_density_reported.set_xlim(density_xlim)
    ax_density_reported.xaxis.set_major_locator(plt.MultipleLocator(0.05))
    ax_density_reported.xaxis.set_major_formatter(plt.FormatStrFormatter('%.2f'))

    flux_ignition_values = [item['ignition_calculated'] for item in calculated_results] + [item['ignition_reported'] for item in reported_results]

    if flux_ignition_values:
        ignition_max = max(flux_ignition_values)
        ax_density_calculated.set_ylim(0, 1.05 * ignition_max)
        ax_density_reported.set_ylim(0, 1.05 * ignition_max)

    if institution_handles_calculated:
        legend1 = ax_density_calculated.legend(institution_handles_calculated.values(), institution_handles_calculated.keys(), loc=institution_legend_loc.get(flux, 'upper right'), framealpha=0.25)
        ax_density_calculated.add_artist(legend1)

    if institution_handles_reported:
        legend1 = ax_density_reported.legend(institution_handles_reported.values(), institution_handles_reported.keys(), loc=institution_legend_loc.get(flux, 'upper right'), framealpha=0.25)
        ax_density_reported.add_artist(legend1)

    orientation_handles_calculated = []
    orientation_labels_calculated = []

    if 'Parallel' in orientations_present_calculated:
        orientation_handles_calculated.append(plt.Line2D([0], [0], color='black', marker='o', linestyle='None'))
        orientation_labels_calculated.append('Parallel')

    if 'Perpendicular' in orientations_present_calculated:
        orientation_handles_calculated.append(plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none', linestyle='None'))
        orientation_labels_calculated.append('Perpendicular')

    orientation_handles_reported = []
    orientation_labels_reported = []

    if 'Parallel' in orientations_present_reported:
        orientation_handles_reported.append(plt.Line2D([0], [0], color='black', marker='o', linestyle='None'))
        orientation_labels_reported.append('Parallel')

    if 'Perpendicular' in orientations_present_reported:
        orientation_handles_reported.append(plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none', linestyle='None'))
        orientation_labels_reported.append('Perpendicular')

    if orientation_handles_calculated:
        ax_density_calculated.legend(orientation_handles_calculated, orientation_labels_calculated, loc=orientation_legend_loc.get(flux, 'upper center'), framealpha=0.25)

    if orientation_handles_reported:
        ax_density_reported.legend(orientation_handles_reported, orientation_labels_reported, loc=orientation_legend_loc.get(flux, 'upper center'), framealpha=0.25)

    fig_density_calculated.tight_layout()
    fig_density_reported.tight_layout()

    fig_density_calculated.savefig(str(base_dir) + f'/Cone/Cone_Density_vs_Ignition_calculated_{flux}.{ex}')
    fig_density_reported.savefig(str(base_dir) + f'/Cone/Cone_Density_vs_Ignition_reported_{flux}.{ex}')

    plt.close(fig_density_calculated)
    plt.close(fig_density_reported)


# Average HRR plot separated by grain orientation

color = cone_color
linestyle_map = {'Parallel': '-', 'Perpendicular': (0, (1.5, 2))}

fig_grain, ax_grain = plt.subplots(figsize=(6, 4))

for series in [f'Cone_{flux}_hor' for flux in cone_flux]:
    flux = series.split('_')[1]
    for orientation in ['Parallel', 'Perpendicular']:

        paths = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
        paths = [p for p in paths if "TEMPLATE" not in str(p)]
        paths = [p for p in paths if p in Cone_Data]

        paths = [p for p in paths if get_grain_orientation(p) == orientation]
        # print(series, orientation, len(paths))

        paths = [p for p in paths if 'UMET' not in str(p)]
        # paths = [p for p in paths if 'UQ' not in str(p)]
        paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
        paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

        if len(paths) == 0:
            continue

        Dataframes = []
        for path in paths:

            df_raw = pd.read_csv(path)
            t_floor = np.ceil(df_raw["Time (s)"].iloc[0])
            t_ceil = np.floor(df_raw["Time (s)"].iloc[-1])

            if pd.isna(t_floor) or pd.isna(t_ceil) or t_ceil <= t_floor:
                continue

            InterpT = np.arange(t_floor, t_ceil + 1, 1)
            df_interp = pd.DataFrame(index=range(len(InterpT)))

            for column in df_raw.columns:
                df_interp[column] = np.interp(InterpT, df_raw["Time (s)"], df_raw[column])

            Dataframes.append(df_interp)

        if len(Dataframes) == 0:
            continue

        merged_df = Dataframes[0]

        for df in Dataframes[1:]:
            merged_df = pd.merge(merged_df, df, on="Time (s)", how="outer", suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}"))

        merged_df.rename(columns={'HRR (kW/m2)': "HRR (kW/m2) 1"}, inplace=True)
        HRR_cols = merged_df.filter(regex=r'^HRR \(kW/m2\)').columns
        df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})

        n = 2
        sum_hrr = merged_df[HRR_cols].rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)
        cnt_hrr = merged_df[HRR_cols].rolling(2*n+1, min_periods=1, center=True).count().sum(axis=1)
        df_average['HRR (kW/m2)'] = sum_hrr / cnt_hrr

        diff = merged_df[HRR_cols].sub(df_average['HRR (kW/m2)'], axis=0)**2

        sum_diff = diff.rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)

        df_average['unc HRR (kW/m2)'] = np.sqrt(sum_diff / (cnt_hrr * (cnt_hrr - 1)))

        ax_grain.plot(df_average['Time (s)'], df_average['HRR (kW/m2)'], color=color[flux], linestyle=linestyle_map[orientation], label=f'{flux}/m$^2$ {orientation}')

        ax_grain.fill_between(df_average['Time (s)'],
                              df_average['HRR (kW/m2)'] - 2*df_average['unc HRR (kW/m2)'],
                              df_average['HRR (kW/m2)'] + 2*df_average['unc HRR (kW/m2)'],
                              color=color[flux],
                              alpha=0.2)

ax_grain.set_ylim(bottom=0, top=250)
ax_grain.set_xlim(right=2500)

ax_grain.set_xlabel('Time [s]')
ax_grain.set_ylabel('HRR [kW/m$^2$]')

orientation_handles = [
    plt.Line2D([0], [0], color='black', linestyle='-'),
    plt.Line2D([0], [0], color='black', linestyle=(0, (1.5, 2)))
]

orientation_labels = ['Parallel', 'Perpendicular']

flux_handles = [plt.Line2D([0], [0], color=color[flux], lw=2) for flux in cone_flux]

flux_labels = [flux.replace('kW', ' kW/m$^2$') for flux in cone_flux]

legend1 = ax_grain.legend(orientation_handles, orientation_labels, loc='upper center')
ax_grain.add_artist(legend1)
ax_grain.legend(flux_handles, flux_labels, loc='upper right')

fig_grain.tight_layout()

fig_grain.savefig(str(base_dir) + '/Cone/Cone_Average_HRR_grain.{}'.format(ex))

plt.close(fig_grain)


# Average HRR plot separated by grain orientation, only fluxes with both orientations

fig_grain_both, ax_grain_both = plt.subplots(figsize=(6, 4))

cone_flux_both = []

for flux in cone_flux:
    series = f'Cone_{flux}_hor'

    paths_parallel = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
    paths_parallel = [p for p in paths_parallel if "TEMPLATE" not in str(p)]
    paths_parallel = [p for p in paths_parallel if p in Cone_Data]
    paths_parallel = [p for p in paths_parallel if get_grain_orientation(p) == 'Parallel']
    paths_parallel = [p for p in paths_parallel if 'UMET' not in str(p)]
    # paths_parallel = [p for p in paths_parallel if 'UQ' not in str(p)]
    paths_parallel = [p for p in paths_parallel if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
    paths_parallel = [p for p in paths_parallel if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

    paths_perpendicular = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
    paths_perpendicular = [p for p in paths_perpendicular if "TEMPLATE" not in str(p)]
    paths_perpendicular = [p for p in paths_perpendicular if p in Cone_Data]
    paths_perpendicular = [p for p in paths_perpendicular if get_grain_orientation(p) == 'Perpendicular']
    paths_perpendicular = [p for p in paths_perpendicular if 'UMET' not in str(p)]
    # paths_perpendicular = [p for p in paths_perpendicular if 'UQ' not in str(p)]
    paths_perpendicular = [p for p in paths_perpendicular if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
    paths_perpendicular = [p for p in paths_perpendicular if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

    if len(paths_parallel) > 0 and len(paths_perpendicular) > 0:
        cone_flux_both.append(flux)

for flux in cone_flux_both:
    series = f'Cone_{flux}_hor'

    for orientation in ['Parallel', 'Perpendicular']:

        paths = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
        paths = [p for p in paths if "TEMPLATE" not in str(p)]
        paths = [p for p in paths if p in Cone_Data]
        paths = [p for p in paths if get_grain_orientation(p) == orientation]
        paths = [p for p in paths if 'UMET' not in str(p)]
        # paths = [p for p in paths if 'UQ' not in str(p)]
        paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
        paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

        if len(paths) == 0:
            continue

        Dataframes = []

        for path in paths:
            df_raw = pd.read_csv(path)
            t_floor = np.ceil(df_raw["Time (s)"].iloc[0])
            t_ceil = np.floor(df_raw["Time (s)"].iloc[-1])

            if pd.isna(t_floor) or pd.isna(t_ceil) or t_ceil <= t_floor:
                continue

            InterpT = np.arange(t_floor, t_ceil + 1, 1)
            df_interp = pd.DataFrame(index=range(len(InterpT)))

            for column in df_raw.columns:
                df_interp[column] = np.interp(InterpT, df_raw["Time (s)"], df_raw[column])

            Dataframes.append(df_interp)

        if len(Dataframes) == 0:
            continue

        merged_df = Dataframes[0]

        for df in Dataframes[1:]:
            merged_df = pd.merge(merged_df, df, on="Time (s)", how="outer", suffixes=("", f" {int(len(merged_df.columns)/2+0.5)}"))

        merged_df.rename(columns={'HRR (kW/m2)': "HRR (kW/m2) 1"}, inplace=True)
        HRR_cols = merged_df.filter(regex=r'^HRR \(kW/m2\)').columns
        df_average = pd.DataFrame({'Time (s)': merged_df['Time (s)']})

        n = 2
        sum_hrr = merged_df[HRR_cols].rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)
        cnt_hrr = merged_df[HRR_cols].rolling(2*n+1, min_periods=1, center=True).count().sum(axis=1)
        df_average['HRR (kW/m2)'] = sum_hrr / cnt_hrr

        diff = merged_df[HRR_cols].sub(df_average['HRR (kW/m2)'], axis=0)**2
        sum_diff = diff.rolling(2*n+1, min_periods=1, center=True).sum().sum(axis=1)
        df_average['unc HRR (kW/m2)'] = np.sqrt(sum_diff / (cnt_hrr * (cnt_hrr - 1)))

        ax_grain_both.plot(df_average['Time (s)'], df_average['HRR (kW/m2)'], color=cone_color[flux], linestyle=linestyle_map[orientation], label=f'{flux}/m$^2$ {orientation}')

        ax_grain_both.fill_between(df_average['Time (s)'], df_average['HRR (kW/m2)'] - 2*df_average['unc HRR (kW/m2)'], df_average['HRR (kW/m2)'] + 2*df_average['unc HRR (kW/m2)'], color=cone_color[flux], alpha=0.2)

ax_grain_both.set_ylim(bottom=0, top=250)
ax_grain_both.set_xlim(right=2500)
ax_grain_both.set_xlabel('Time [s]')
ax_grain_both.set_ylabel('HRR [kW/m$^2$]')

orientation_handles = [
    plt.Line2D([0], [0], color='black', linestyle='-'),
    plt.Line2D([0], [0], color='black', linestyle=(0, (1.5, 2)))
]

orientation_labels = ['Parallel', 'Perpendicular']

flux_handles = [plt.Line2D([0], [0], color=cone_color[flux], lw=2) for flux in cone_flux_both]
flux_labels = [flux.replace('kW', ' kW/m$^2$') for flux in cone_flux_both]

legend1 = ax_grain_both.legend(orientation_handles, orientation_labels, loc='upper center')
ax_grain_both.add_artist(legend1)
ax_grain_both.legend(flux_handles, flux_labels, loc='upper right')

fig_grain_both.tight_layout()
fig_grain_both.savefig(str(base_dir) + '/Cone/Cone_Average_HRR_grain_both_orientations.{}'.format(ex))
plt.close(fig_grain_both)

# Average HRR plots for each grain orientation separately

for orientation in ['Parallel', 'Perpendicular']:

    fig_orientation, ax_orientation = plt.subplots(figsize=(6, 4))

    for flux in cone_flux:

        paths = [
            p for p in Cone_Data
            if f'_Cone_{flux}_hor' in p.stem
        ]

        paths = [
            p for p in paths
            if get_grain_orientation(p) == orientation
        ]

        # Same exclusions as in the other Cone average HRR plots
        paths = [p for p in paths if 'UMET' not in str(p)]
        paths = [
            p for p in paths
            if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem
        ]
        paths = [
            p for p in paths
            if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem
        ]

        if len(paths) == 0:
            continue

        df_average = average_cone_paths(paths)

        if df_average is None:
            continue

        ax_orientation.plot(
            df_average['Time (s)'],
            df_average['HRR (kW/m2)'],
            color=cone_color[flux],
            label=flux + '/m$^2$'
        )

        ax_orientation.fill_between(
            df_average['Time (s)'],
            df_average['HRR (kW/m2)'] - 2*df_average['unc HRR (kW/m2)'],
            df_average['HRR (kW/m2)'] + 2*df_average['unc HRR (kW/m2)'],
            color=cone_color[flux],
            alpha=0.2
        )

    ax_orientation.set_ylim(bottom=0, top=250)
    ax_orientation.set_xlim(-50, 2500)
    ax_orientation.set_xlabel('Time [s]')
    ax_orientation.set_ylabel('HRR [kW/m$^2$]')
    ax_orientation.legend()

    fig_orientation.tight_layout()

    fig_orientation.savefig(
        str(base_dir) + f'/Cone/Cone_Average_HRR_{orientation.lower()}.{ex}'
    )

    plt.close(fig_orientation)

# Average HRR comparison of grain orientations for each heat flux separately

for flux in cone_flux_both:

    fig_flux_grain, ax_flux_grain = plt.subplots(figsize=(6, 4))

    for orientation in ['Parallel', 'Perpendicular']:

        paths = [
            p for p in Cone_Data
            if f'_Cone_{flux}_hor' in p.stem
        ]

        paths = [
            p for p in paths
            if get_grain_orientation(p) == orientation
        ]

        # Same exclusions as in the other Cone average HRR plots
        paths = [p for p in paths if 'UMET' not in str(p)]
        paths = [
            p for p in paths
            if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem
        ]
        paths = [
            p for p in paths
            if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem
        ]

        if len(paths) == 0:
            continue

        df_average = average_cone_paths(paths)

        if df_average is None:
            continue

        ax_flux_grain.plot(
            df_average['Time (s)'],
            df_average['HRR (kW/m2)'],
            color=cone_color[flux],
            linestyle=linestyle_map[orientation],
            label=orientation
        )

        ax_flux_grain.fill_between(
            df_average['Time (s)'],
            df_average['HRR (kW/m2)'] - 2*df_average['unc HRR (kW/m2)'],
            df_average['HRR (kW/m2)'] + 2*df_average['unc HRR (kW/m2)'],
            color=cone_color[flux],
            alpha=0.2
        )

    ax_flux_grain.set_ylim(bottom=0, top=250)
    ax_flux_grain.set_xlim(-50, 2500)
    ax_flux_grain.set_xlabel('Time [s]')
    ax_flux_grain.set_ylabel('HRR [kW/m$^2$]')
    ax_flux_grain.legend()

    fig_flux_grain.tight_layout()

    fig_flux_grain.savefig(
        str(base_dir) + f'/Cone/Cone_Average_HRR_grain_{flux}.{ex}'
    )

    plt.close(fig_flux_grain)

# Average gasification MLR plots

color = {'20kW': 'green', '30kW': 'blue', '40kW': 'orange', '45kW': 'cyan', '50kW': 'black', '60kW': 'red', '70kW': 'purple'}

gas_average_sets = {
    'All': None,
    'CAPA': '_CAPA_',
    'Gasification': '_Gasification_'
}

for dataset_name, dataset_filter in gas_average_sets.items():

    fig_gas_avg, ax_gas_avg = plt.subplots(figsize=(6, 4))

    for flux in sorted(gas_flux):

        paths = [p for p in Gasification_Data if f'_{flux}_' in p.name]
        # print(f'\nGasification MLR {flux}')
        #
        # for p in paths:
        #     print(p.stem)
        paths = [p for p in paths if 'Wood' in p.name]
        paths = [p for p in paths if 'TEMPLATE' not in p.name]

        if dataset_filter is not None:
            paths = [p for p in paths if dataset_filter in p.name]

        # print(f'\nAverage gasification MLR {dataset_name} {flux}')
        # for p in paths:
        #     print(p.stem)

        df_average = average_gasification_paths(paths)

        if df_average is None:
            continue

        ax_gas_avg.plot(df_average['Time (s)'], df_average['MLR'], color=color[flux], label=flux.replace('kW', ' kW/m$^2$'))

        ax_gas_avg.fill_between(df_average['Time (s)'], df_average['MLR'] - 2*df_average['unc MLR'], df_average['MLR'] + 2*df_average['unc MLR'], color=color[flux], alpha=0.2)

    ax_gas_avg.set_ylim(bottom=0)
    ax_gas_avg.set_ylim(top=15)
    ax_gas_avg.set_xlabel('Time [s]')
    ax_gas_avg.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')

    ax_gas_avg.legend()

    fig_gas_avg.tight_layout()

    if dataset_name == 'All':
        fig_gas_avg.savefig(str(base_dir) + '/Cone/Gasification_Average_MLR.{}'.format(ex))
    else:
        fig_gas_avg.savefig(str(base_dir) + f'/Cone/Gasification_Average_MLR_{dataset_name}.{ex}')

    plt.close(fig_gas_avg)



# Average gasification MLR plot separated by grain orientation

color = {'20kW': 'green', '30kW': 'blue', '40kW': 'orange', '45kW': 'cyan', '50kW': 'black', '60kW': 'red', '70kW': 'purple'}
linestyle_map = {'Parallel': '-', 'Perpendicular': (0, (1.5, 2))}

fig_gas_grain, ax_gas_grain = plt.subplots(figsize=(6, 4))

for flux in sorted(gas_flux):

    for orientation in ['Parallel', 'Perpendicular']:

        paths = [p for p in Gasification_Data if f'_{flux}_' in p.name]
        paths = [p for p in paths if 'Wood' in p.name]
        paths = [p for p in paths if 'TEMPLATE' not in p.name]
        paths = [p for p in paths if '_Wood_Gasification_' in p.name]
        paths = [p for p in paths if get_grain_orientation(p) == orientation]

        df_average = average_gasification_paths(paths)

        if df_average is None:
            continue

        ax_gas_grain.plot(df_average['Time (s)'], df_average['MLR'], color=color[flux], linestyle=linestyle_map[orientation], label=f'{flux} {orientation}')

        ax_gas_grain.fill_between(df_average['Time (s)'], df_average['MLR'] - 2*df_average['unc MLR'], df_average['MLR'] + 2*df_average['unc MLR'], color=color[flux], alpha=0.2)

ax_gas_grain.set_ylim(bottom=0)
ax_gas_grain.set_ylim(top=15)
ax_gas_grain.set_xlabel('Time [s]')
ax_gas_grain.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')

orientation_handles = [
    plt.Line2D([0], [0], color='black', linestyle='-'),
    plt.Line2D([0], [0], color='black', linestyle=(0, (1.5, 2)))
]

orientation_labels = ['Parallel', 'Perpendicular']

used_fluxes = []
for flux in sorted(gas_flux):

    paths = [p for p in Gasification_Data if f'_{flux}_' in p.name]
    paths = [p for p in paths if '_Wood_Gasification_' in p.name]

    if len(paths) > 0:
        used_fluxes.append(flux)

flux_handles = [plt.Line2D([0], [0], color=color[flux], lw=2) for flux in used_fluxes]
flux_labels = [flux.replace('kW', ' kW/m$^2$') for flux in used_fluxes]

legend1 = ax_gas_grain.legend(orientation_handles, orientation_labels, loc='upper center')
ax_gas_grain.add_artist(legend1)
ax_gas_grain.legend(flux_handles, flux_labels, loc='upper right')

fig_gas_grain.tight_layout()
fig_gas_grain.savefig(str(base_dir) + '/Cone/Gasification_Average_MLR_Gasification_grain.{}'.format(ex))
plt.close(fig_gas_grain)

for orientation in ['Parallel', 'Perpendicular']:
    fig, ax = plt.subplots(figsize=(6, 4))

    for flux in sorted(gas_flux):
        paths = [p for p in Gasification_Data if f'_{flux}_' in p.name and '_Wood_Gasification_' in p.name and 'TEMPLATE' not in p.name and get_grain_orientation(p) == orientation]
        df_average = average_gasification_paths(paths)

        if df_average is None:
            continue

        ax.plot(df_average['Time (s)'], df_average['MLR'], color=color[flux], label=flux.replace('kW', ' kW/m$^2$'))
        ax.fill_between(df_average['Time (s)'], df_average['MLR'] - 2*df_average['unc MLR'], df_average['MLR'] + 2*df_average['unc MLR'], color=color[flux], alpha=0.2)

    ax.set_ylim(0, 15)
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')
    ax.legend()
    fig.tight_layout()
    fig.savefig(str(base_dir) + f'/Cone/Gasification_Average_MLR_Gasification_{orientation}.{ex}')
    plt.close(fig)


# Average gasification MLR plots separated by grain orientation for each heat flux

for flux in used_fluxes:

    fig_gas_flux, ax_gas_flux = plt.subplots(figsize=(6, 4))

    ymax = 0

    for orientation in ['Parallel', 'Perpendicular']:

        paths = [p for p in Gasification_Data if f'_{flux}_' in p.name]
        paths = [p for p in paths if '_Wood_Gasification_' in p.name]
        paths = [p for p in paths if 'TEMPLATE' not in p.name]
        paths = [p for p in paths if get_grain_orientation(p) == orientation]

        df_average = average_gasification_paths(paths)

        if df_average is None:
            continue

        upper = df_average['MLR'] + 2*df_average['unc MLR']
        ymax = max(ymax, np.nanmax(upper))

        ax_gas_flux.plot(df_average['Time (s)'], df_average['MLR'], color=color[flux], linestyle=linestyle_map[orientation], linewidth=2, label=orientation)

        ax_gas_flux.fill_between(df_average['Time (s)'], df_average['MLR'] - 2*df_average['unc MLR'], upper, color=color[flux], alpha=0.2)

    ax_gas_flux.set_ylim(bottom=0, top=1.1*ymax)
    ax_gas_flux.set_xlabel('Time [s]')
    ax_gas_flux.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')
    ax_gas_flux.set_title(flux.replace('kW', ' kW/m$^2$'))
    ax_gas_flux.legend(framealpha=0.25)

    fig_gas_flux.tight_layout()
    fig_gas_flux.savefig(str(base_dir) + f'/Cone/Gasification_Average_MLR_Gasification_grain_{flux}.{ex}')
    plt.close(fig_gas_flux)


# Ignition time versus heat of combustion averaged by institution and grain orientation

marker_map = {'Parallel': 'o', 'Perpendicular': '^'}

ignition_hoc_results = []

for flux in cone_flux:
    series = f'Cone_{flux}_hor'
    paths = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
    paths = [p for p in paths if "TEMPLATE" not in str(p)]
    paths = [p for p in paths if p in Cone_Data]
    paths = [p for p in paths if 'UMET' not in str(p)]
    # paths = [p for p in paths if 'UQ' not in str(p)]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

    for path in paths:
        df_raw = pd.read_csv(path)

        if not (df_raw['HRR (kW/m2)'] >= 24).any():
            continue

        df = calculate_int_HRR(df_raw)

        ignition_index = df[df['HRR (kW/m2)'] >= 24].index[0]
        ignition_time_calculated = df["Time (s)"].iloc[ignition_index]
        ignition_time_reported = get_reported_ignition_time(path)

        index_start = df[df['HRR (kW/m2)'] >= 24].index[0]
        index_end = df[df['HRR (kW/m2)'] >= 24].index[-1]

        A_surf = get_cone_area(path)

        HOC = A_surf * (df['Int HRR'][index_end] - df['Int HRR'][index_start]) / (df['Mass (g)'][index_start] - df['Mass (g)'][index_end])

        institution = path.stem.split('_')[0]
        label, color = label_def(institution)
        orientation = get_grain_orientation(path)

        ignition_hoc_results.append({
            'flux': flux,
            'Institution': institution,
            'Duck': label,
            'color': color,
            'orientation': orientation,
            'ignition time calculated': ignition_time_calculated,
            'ignition time reported': ignition_time_reported,
            'HOC': HOC
        })

ignition_hoc_df = pd.DataFrame(ignition_hoc_results)

hoc_values = ignition_hoc_df['HOC'].dropna()
hoc_min = hoc_values.min()
hoc_max = hoc_values.max()
hoc_margin = 0.05 * (hoc_max - hoc_min)
hoc_ylim = (hoc_min - hoc_margin, hoc_max + hoc_margin)

for flux in cone_flux:

    fig_ign_hoc_calculated, ax_ign_hoc_calculated = plt.subplots(figsize=(6, 4))
    fig_ign_hoc_reported, ax_ign_hoc_reported = plt.subplots(figsize=(6, 4))

    results_df = ignition_hoc_df[ignition_hoc_df['flux'] == flux]

    if len(results_df) == 0:
        plt.close(fig_ign_hoc_calculated)
        plt.close(fig_ign_hoc_reported)
        continue

    grouped = results_df.groupby(['Institution', 'Duck', 'color', 'orientation'])

    for (institution, duck, color, orientation), group in grouped:

        ax_ign_hoc_calculated.errorbar(
            group['ignition time calculated'].mean(),
            group['HOC'].mean(),
            xerr=group['ignition time calculated'].std(ddof=1),
            yerr=group['HOC'].std(ddof=1),
            fmt=marker_map[orientation],
            capsize=5,
            capthick=2,
            markersize=8,
            color=color,
            label=duck
        )

        reported_group = group.dropna(subset=['ignition time reported'])

        if len(reported_group) > 0:
            ax_ign_hoc_reported.errorbar(
                reported_group['ignition time reported'].mean(),
                reported_group['HOC'].mean(),
                xerr=reported_group['ignition time reported'].std(ddof=1),
                yerr=reported_group['HOC'].std(ddof=1),
                fmt=marker_map[orientation],
                capsize=5,
                capthick=2,
                markersize=8,
                color=color,
                label=duck
            )

    ax_ign_hoc_calculated.set_xlabel('Calculated time to ignition [s]', fontsize=12)
    ax_ign_hoc_calculated.set_ylabel('Heat of combustion [kJ/g]', fontsize=12)
    ax_ign_hoc_calculated.set_ylim(hoc_ylim)
    ax_ign_hoc_calculated.set_title(f'{flux}/m$^2$')

    ax_ign_hoc_reported.set_xlabel('Reported time to ignition [s]', fontsize=12)
    ax_ign_hoc_reported.set_ylabel('Heat of combustion [kJ/g]', fontsize=12)
    ax_ign_hoc_reported.set_ylim(hoc_ylim)
    ax_ign_hoc_reported.set_title(f'{flux}/m$^2$')

    xmin_calculated, xmax_calculated = ax_ign_hoc_calculated.get_xlim()
    xmin_reported, xmax_reported = ax_ign_hoc_reported.get_xlim()

    xmin = min(xmin_calculated, xmin_reported)
    xmax = max(xmax_calculated, xmax_reported)

    ax_ign_hoc_calculated.set_xlim(xmin, xmax)
    ax_ign_hoc_reported.set_xlim(xmin, xmax)

    for ax in [ax_ign_hoc_calculated, ax_ign_hoc_reported]:
        handles, labels = ax.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))

        if by_label:
            legend_loc = 'upper right' if flux == '30kW' and ax is ax_ign_hoc_reported else 'best'
            legend1 = ax.legend(by_label.values(), by_label.keys(), loc=legend_loc, framealpha=0.25)
            ax.add_artist(legend1)

        orientation_handles = [
            plt.Line2D([0], [0], color='black', marker='o', linestyle='None', label='Parallel'),
            plt.Line2D([0], [0], color='black', marker='^', linestyle='None', label='Perpendicular')
        ]

        ax.legend(orientation_handles, ['Parallel', 'Perpendicular'], loc='lower right', framealpha=0.25)

        ax.text(0.02, 0.03, r'Error bars: $\pm$1 SD', transform=ax.transAxes, ha='left', va='bottom', fontsize=9)

    fig_ign_hoc_calculated.tight_layout()
    fig_ign_hoc_reported.tight_layout()

    fig_ign_hoc_calculated.savefig(str(base_dir) + f'/Cone/Cone_Ignition_calculated_vs_HOC_{flux}.{ex}')
    fig_ign_hoc_reported.savefig(str(base_dir) + f'/Cone/Cone_Ignition_reported_vs_HOC_{flux}.{ex}')

    plt.close(fig_ign_hoc_calculated)
    plt.close(fig_ign_hoc_reported)



# =============================================================================
# Calculated versus reported heat of combustion
# =============================================================================

hoc_comparison_data = []

for path in Cone_Data:
    if "TEMPLATE" in str(path):
        continue
    if 'UMET' in str(path):
        continue
    if 'IMT_Wood_Cone_25kW_hor_R2' in path.stem:
        continue
    if 'IMT_Wood_Cone_25kW_hor_R5' in path.stem:
        continue

    df_raw = pd.read_csv(path)

    if not (df_raw['HRR (kW/m2)'] >= 24).any():
        continue

    ignition_time_reported = get_reported_ignition_time(path)

    if pd.isna(ignition_time_reported):
        continue

    df = calculate_int_HRR(df_raw)

    index_start_calculated = df[df['HRR (kW/m2)'] >= 24].index[0]
    index_start_reported = (df['Time (s)'] - ignition_time_reported).abs().idxmin()
    index_end = df[df['HRR (kW/m2)'] >= 24].index[-1]

    if index_start_reported >= index_end:
        continue

    A_surf = get_cone_area(path)

    HOC_calculated = A_surf * (df['Int HRR'][index_end] - df['Int HRR'][index_start_calculated]) / (df['Mass (g)'][index_start_calculated] - df['Mass (g)'][index_end])
    HOC_reported = A_surf * (df['Int HRR'][index_end] - df['Int HRR'][index_start_reported]) / (df['Mass (g)'][index_start_reported] - df['Mass (g)'][index_end])

    institution = path.stem.split('_')[0]
    label, color_inst = label_def(institution)
    orientation = get_grain_orientation(path)

    hoc_comparison_data.append({
        'HOC calculated': HOC_calculated,
        'HOC reported': HOC_reported,
        'label': label,
        'color': color_inst,
        'orientation': orientation
    })

fig_hoc_compare, ax_hoc_compare = plt.subplots(figsize=(6, 6))

institution_handles = {}
orientations_present = []
all_hoc_values = []

for item in hoc_comparison_data:
    if item['orientation'] not in orientations_present:
        orientations_present.append(item['orientation'])

    if item['orientation'] == 'Perpendicular':
        ax_hoc_compare.scatter(item['HOC calculated'], item['HOC reported'], facecolors='none', edgecolors=item['color'], marker='^', s=70, linewidths=1.5)
    else:
        ax_hoc_compare.scatter(item['HOC calculated'], item['HOC reported'], color=item['color'], marker='x', s=70)

    institution_handles[item['label']] = plt.Line2D([0], [0], color=item['color'], marker='o', linestyle='None', label=item['label'])
    all_hoc_values.extend([item['HOC calculated'], item['HOC reported']])

if all_hoc_values:
    data_min = min(all_hoc_values)
    data_max = max(all_hoc_values)
    margin = 0.05 * (data_max - data_min)

    axis_min = data_min - margin
    axis_max = data_max + margin

    ax_hoc_compare.plot([axis_min, axis_max], [axis_min, axis_max], 'k--', linewidth=1)
    ax_hoc_compare.set_xlim(axis_min, axis_max)
    ax_hoc_compare.set_ylim(axis_min, axis_max)

ax_hoc_compare.set_xlabel('Heat of combustion using calculated ignition time [kJ/g]')
ax_hoc_compare.set_ylabel('Heat of combustion using reported ignition time [kJ/g]')

if institution_handles:
    legend1 = ax_hoc_compare.legend(institution_handles.values(), institution_handles.keys(), loc='upper left', framealpha=0.25)
    ax_hoc_compare.add_artist(legend1)

orientation_handles = []

if 'Parallel' in orientations_present:
    orientation_handles.append(plt.Line2D([0], [0], color='black', marker='x', linestyle='None', label='Parallel'))

if 'Perpendicular' in orientations_present:
    orientation_handles.append(plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none', linestyle='None', label='Perpendicular'))

if orientation_handles:
    ax_hoc_compare.legend(handles=orientation_handles, loc='lower right', framealpha=0.25)

fig_hoc_compare.tight_layout()
fig_hoc_compare.savefig(str(base_dir) + f'/Cone/Cone_HOC_calculated_vs_reported.{ex}')
plt.close(fig_hoc_compare)



# ------------------------------------
# region ignition time and heat of combustion versus heat flux
# ------------------------------------

marker_map = {'Parallel': 'o', 'Perpendicular': '^'}
offset_map = {'Parallel': -0.8, 'Perpendicular': 0.8}

plot_configs = {
    'ignition time calculated': {'ylabel': 'Calculated time to ignition [s]', 'filename': 'Cone_Ignition_time_calculated_vs_Flux'},
    'ignition time reported': {'ylabel': 'Reported time to ignition [s]', 'filename': 'Cone_Ignition_time_reported_vs_Flux'},
    'HOC': {'ylabel': 'Heat of combustion [kJ/g]', 'filename': 'Cone_HOC_vs_Flux'}
}

# Collect individual experimental values

results = []

for flux in cone_flux:
    series = f'Cone_{flux}_hor'
    paths = list(DATA_DIR.glob(f"*/*{series}*_[rR]*.csv"))
    paths = [p for p in paths if "TEMPLATE" not in str(p)]
    paths = [p for p in paths if p in Cone_Data]
    paths = [p for p in paths if 'UMET' not in str(p)]
    # paths = [p for p in paths if 'UQ' not in str(p)]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R2' not in p.stem]
    paths = [p for p in paths if 'IMT_Wood_Cone_25kW_hor_R5' not in p.stem]

    for path in paths:
        df_raw = pd.read_csv(path)

        if not (df_raw['HRR (kW/m2)'] >= 24).any():
            continue

        df = calculate_int_HRR(df_raw)

        ignition_index = df[df['HRR (kW/m2)'] >= 24].index[0]
        ignition_time_calculated = df["Time (s)"].iloc[ignition_index]
        ignition_time_reported = get_reported_ignition_time(path)

        index_start = df[df['HRR (kW/m2)'] >= 24].index[0]
        index_end = df[df['HRR (kW/m2)'] >= 24].index[-1]

        A_surf = get_cone_area(path)

        HOC = A_surf * (df['Int HRR'][index_end] - df['Int HRR'][index_start]) / (df['Mass (g)'][index_start] - df['Mass (g)'][index_end])

        institution = path.stem.split('_')[0]
        label, color = label_def(institution)
        orientation = get_grain_orientation(path)

        results.append({
            'flux': flux,
            'flux_value': int(flux.replace('kW', '')),
            'Institution': institution,
            'Duck': label,
            'color': color,
            'orientation': orientation,
            'ignition time calculated': ignition_time_calculated,
            'ignition time reported': ignition_time_reported,
            'HOC': HOC
        })

# Prepare data for plotting

results_df = pd.DataFrame(results)

if len(results_df) > 0:
    grouped = results_df.groupby(['flux', 'flux_value', 'Institution', 'Duck', 'color', 'orientation'])

    ignition_values = pd.concat([
        results_df['ignition time calculated'],
        results_df['ignition time reported']
    ]).dropna()

    ignition_ymin = ignition_values.min()
    ignition_ymax = ignition_values.max()
    ignition_margin = 0.05 * (ignition_ymax - ignition_ymin)

    ignition_ymin -= ignition_margin
    ignition_ymax += ignition_margin

# Generate ignition time, HOC and inverse-square-root plots

    # Calculated ignition time, reported ignition time and HOC plots

    for quantity in ['ignition time calculated', 'ignition time reported', 'HOC']:

        config = plot_configs[quantity]

        fig_flux, ax_flux = plt.subplots(figsize=(7.5, 4))
        institution_handles = {}

        orientation_handles = [
            plt.Line2D([0], [0], color='black', marker='o', linestyle='None', label='Parallel'),
            plt.Line2D([0], [0], color='black', marker='^', markerfacecolor='none', linestyle='None',
                       label='Perpendicular')
        ]

        for (flux, flux_value, institution, duck, color, orientation), group in grouped:

            valid_group = group.dropna(subset=[quantity])

            if len(valid_group) == 0:
                continue

            x = flux_value + offset_map[orientation]
            y_mean = valid_group[quantity].mean()
            y_min = valid_group[quantity].min()
            y_max = valid_group[quantity].max()

            ax_flux.errorbar(x, y_mean, yerr=[[y_mean - y_min], [y_max - y_mean]], fmt=marker_map[orientation],
                             capsize=5, capthick=2, markersize=8, color=color)

            institution_handles[duck] = plt.Line2D([0], [0], color=color, marker='o', linestyle='None', label=duck)

        ax_flux.set_xlabel('Incident heat flux [kW/m$^2$]')
        ax_flux.set_ylabel(config['ylabel'])
        ax_flux.set_xticks([0] + [int(flux.replace('kW', '')) for flux in cone_flux])
        ax_flux.set_xticklabels(['0'] + [flux.replace('kW', '') for flux in cone_flux])

        if quantity in ['ignition time calculated', 'ignition time reported']:
            ax_flux.set_ylim(ignition_ymin, ignition_ymax)

        if quantity == 'HOC':
            hoc_values = results_df['HOC'].dropna()
            hoc_min = hoc_values.min()
            hoc_max = hoc_values.max()
            hoc_margin = 0.05 * (hoc_max - hoc_min)
            ax_flux.set_ylim(hoc_min - hoc_margin, hoc_max + hoc_margin)

        legend1 = ax_flux.legend(institution_handles.values(), institution_handles.keys(), loc='upper left',
                                 framealpha=0.25)
        ax_flux.add_artist(legend1)
        ax_flux.legend(handles=orientation_handles, loc='upper center', framealpha=0.25)

        ax_flux.text(0.02, 0.03, 'Error bars: min–max', transform=ax_flux.transAxes, ha='left', va='bottom', fontsize=9)

        fig_flux.tight_layout()
        fig_flux.savefig(str(base_dir) + f"/Cone/{config['filename']}.{ex}", bbox_inches='tight')
        plt.close(fig_flux)

    # Inverse-square-root ignition plots with regressions

    results_df['ignition time calculated inv sqrt'] = results_df['ignition time calculated'] ** (-0.5)
    results_df['ignition time reported inv sqrt'] = results_df['ignition time reported'] ** (-0.5)

    inverse_configs = {
        'ignition time calculated inv sqrt': {
            'label': 'Calculated',
            'ylabel': r'Calculated ignition time$^{-1/2}$ [s$^{-1/2}$]',
            'filename': 'Cone_Ignition_time_calculated_inv_sqrt_vs_Flux'
        },
        'ignition time reported inv sqrt': {
            'label': 'Reported',
            'ylabel': r'Reported ignition time$^{-1/2}$ [s$^{-1/2}$]',
            'filename': 'Cone_Ignition_time_reported_inv_sqrt_vs_Flux'
        }
    }

    regression_results = {}
    regression_results_mean = {}

    for quantity, config in inverse_configs.items():

        # Individual measurements

        fig_flux, ax_flux = plt.subplots(figsize=(7.5, 4))
        institution_handles = {}

        valid_results = results_df.dropna(subset=[quantity])

        for _, row in valid_results.iterrows():

            if row['orientation'] == 'Perpendicular':
                ax_flux.scatter(row['flux_value'], row[quantity], facecolors='none', edgecolors=row['color'],
                                marker='^', s=70, linewidths=1.5, zorder=4)
            else:
                ax_flux.scatter(row['flux_value'], row[quantity], color=row['color'], marker='x', s=70, linewidths=1,
                                zorder=4)

            institution_handles[row['Duck']] = plt.Line2D([0], [0], color=row['color'], marker='o', linestyle='None',
                                                          label=row['Duck'])

        for (institution, duck, color), institution_subset in valid_results.groupby(['Institution', 'Duck', 'color'],
                                                                                    sort=False):

            for orientation, linestyle in [('Parallel', '-'), ('Perpendicular', '--')]:

                subset = institution_subset[institution_subset['orientation'] == orientation]

                if len(subset) < 2 or subset['flux_value'].nunique() < 2:
                    continue

                x = subset['flux_value'].to_numpy()
                y = subset[quantity].to_numpy()

                slope, intercept = np.polyfit(x, y, 1)
                y_pred = slope * x + intercept
                denominator = np.sum((y - np.mean(y)) ** 2)
                r_squared = 1 - np.sum((y - y_pred) ** 2) / denominator if denominator > 0 else np.nan
                zero_flux = -intercept / slope if not np.isclose(slope, 0) else np.nan
                sign = '+' if intercept >= 0 else '-'
                equation = f'$y = {slope:.5f}x {sign} {abs(intercept):.5f}$'

                x_fit = np.linspace(0, results_df['flux_value'].max(), 100)
                ax_flux.plot(x_fit, slope * x_fit + intercept, color=color, linestyle=linestyle, linewidth=0.8,
                             alpha=0.55, zorder=2)

                key = (duck, orientation)

                if key not in regression_results:
                    regression_results[key] = {'Institution': duck, 'Grain orientation': orientation}

                regression_results[key][f"{config['label']} equation"] = equation
                regression_results[key][f"{config['label']} R2"] = f'${r_squared:.3f}$' if np.isfinite(
                    r_squared) else '--'
                regression_results[key][f"{config['label']} CHF"] = f'${zero_flux:.2f}$' if np.isfinite(
                    zero_flux) else '--'

        for orientation, linestyle in [('Parallel', '-'), ('Perpendicular', '--')]:

            subset = valid_results[valid_results['orientation'] == orientation]

            if len(subset) < 2 or subset['flux_value'].nunique() < 2:
                continue

            x = subset['flux_value'].to_numpy()
            y = subset[quantity].to_numpy()

            slope, intercept = np.polyfit(x, y, 1)
            y_pred = slope * x + intercept
            denominator = np.sum((y - np.mean(y)) ** 2)
            r_squared = 1 - np.sum((y - y_pred) ** 2) / denominator if denominator > 0 else np.nan
            zero_flux = -intercept / slope if not np.isclose(slope, 0) else np.nan
            sign = '+' if intercept >= 0 else '-'
            equation = f'$y = {slope:.5f}x {sign} {abs(intercept):.5f}$'

            x_fit = np.linspace(0, results_df['flux_value'].max(), 100)
            ax_flux.plot(x_fit, slope * x_fit + intercept, color='black', linestyle=linestyle, linewidth=1.2, zorder=3)

            key = ('All institutions', orientation)

            if key not in regression_results:
                regression_results[key] = {'Institution': 'All institutions', 'Grain orientation': orientation}

            regression_results[key][f"{config['label']} equation"] = equation
            regression_results[key][f"{config['label']} R2"] = f'${r_squared:.3f}$' if np.isfinite(r_squared) else '--'
            regression_results[key][f"{config['label']} CHF"] = f'${zero_flux:.2f}$' if np.isfinite(zero_flux) else '--'

        orientation_handles = [
            plt.Line2D([0], [0], color='black', linestyle='-', marker='x', label='Parallel'),
            plt.Line2D([0], [0], color='black', linestyle='--', marker='^', markerfacecolor='white',
                       markeredgecolor='black', label='Perpendicular')
        ]

        ax_flux.set_xlabel('Incident heat flux [kW/m$^2$]')
        ax_flux.set_ylabel(config['ylabel'])
        ax_flux.set_xticks([0] + [int(flux.replace('kW', '')) for flux in cone_flux])
        ax_flux.set_xticklabels(['0'] + [flux.replace('kW', '') for flux in cone_flux])
        ax_flux.set_xlim(left=0)
        ax_flux.set_ylim(0, 1)

        legend1 = ax_flux.legend(institution_handles.values(), institution_handles.keys(), loc='upper left',
                                 framealpha=0.25)
        ax_flux.add_artist(legend1)
        ax_flux.legend(handles=orientation_handles, loc='upper center', framealpha=0.25)

        fig_flux.tight_layout()
        fig_flux.savefig(str(base_dir) + f"/Cone/{config['filename']}.{ex}", bbox_inches='tight')
        plt.close(fig_flux)

        # Mean values with standard deviation

        mean_results = valid_results.groupby(['Institution', 'Duck', 'color', 'orientation', 'flux_value'],
                                             as_index=False, sort=False).agg(
            mean_value=(quantity, 'mean'),
            std_value=(quantity, lambda x: x.std(ddof=1))
        )

        fig_flux_mean, ax_flux_mean = plt.subplots(figsize=(7.5, 4))
        institution_handles = {}

        for _, row in mean_results.iterrows():

            if pd.notna(row['std_value']):
                ax_flux_mean.errorbar(row['flux_value'], row['mean_value'], yerr=row['std_value'],
                                      fmt='x' if row['orientation'] == 'Parallel' else '^',
                                      markerfacecolor='none' if row['orientation'] == 'Perpendicular' else row['color'],
                                      markeredgecolor=row['color'], color=row['color'], capsize=5, capthick=1.0,
                                      markersize=8, linewidth=1, zorder=4)
            else:
                if row['orientation'] == 'Perpendicular':
                    ax_flux_mean.scatter(row['flux_value'], row['mean_value'], facecolors='none',
                                         edgecolors=row['color'], marker='^', s=70, linewidths=1.5, zorder=4)
                else:
                    ax_flux_mean.scatter(row['flux_value'], row['mean_value'], color=row['color'], marker='x', s=70,
                                         linewidths=1, zorder=4)

            institution_handles[row['Duck']] = plt.Line2D([0], [0], color=row['color'], marker='o', linestyle='None',
                                                          label=row['Duck'])

        for (institution, duck, color), institution_subset in mean_results.groupby(['Institution', 'Duck', 'color'],
                                                                                   sort=False):

            for orientation, linestyle in [('Parallel', '-'), ('Perpendicular', '--')]:

                subset = institution_subset[institution_subset['orientation'] == orientation]

                if len(subset) < 2 or subset['flux_value'].nunique() < 2:
                    continue

                x = subset['flux_value'].to_numpy()
                y = subset['mean_value'].to_numpy()

                slope, intercept = np.polyfit(x, y, 1)
                y_pred = slope * x + intercept
                denominator = np.sum((y - np.mean(y)) ** 2)
                r_squared = 1 - np.sum((y - y_pred) ** 2) / denominator if denominator > 0 else np.nan
                zero_flux = -intercept / slope if not np.isclose(slope, 0) else np.nan
                sign = '+' if intercept >= 0 else '-'
                equation = f'$y = {slope:.5f}x {sign} {abs(intercept):.5f}$'

                x_fit = np.linspace(0, results_df['flux_value'].max(), 100)
                ax_flux_mean.plot(x_fit, slope * x_fit + intercept, color=color, linestyle=linestyle, linewidth=0.8,
                                  alpha=0.55, zorder=2)

                key = (duck, orientation)

                if key not in regression_results_mean:
                    regression_results_mean[key] = {'Institution': duck, 'Grain orientation': orientation}

                regression_results_mean[key][f"{config['label']} equation"] = equation
                regression_results_mean[key][f"{config['label']} R2"] = f'${r_squared:.3f}$' if np.isfinite(
                    r_squared) else '--'
                regression_results_mean[key][f"{config['label']} CHF"] = f'${zero_flux:.2f}$' if np.isfinite(
                    zero_flux) else '--'

        for orientation, linestyle in [('Parallel', '-'), ('Perpendicular', '--')]:

            subset = mean_results[mean_results['orientation'] == orientation]

            if len(subset) < 2 or subset['flux_value'].nunique() < 2:
                continue

            x = subset['flux_value'].to_numpy()
            y = subset['mean_value'].to_numpy()

            slope, intercept = np.polyfit(x, y, 1)
            y_pred = slope * x + intercept
            denominator = np.sum((y - np.mean(y)) ** 2)
            r_squared = 1 - np.sum((y - y_pred) ** 2) / denominator if denominator > 0 else np.nan
            zero_flux = -intercept / slope if not np.isclose(slope, 0) else np.nan
            sign = '+' if intercept >= 0 else '-'
            equation = f'$y = {slope:.5f}x {sign} {abs(intercept):.5f}$'

            x_fit = np.linspace(0, results_df['flux_value'].max(), 100)
            ax_flux_mean.plot(x_fit, slope * x_fit + intercept, color='black', linestyle=linestyle, linewidth=1.2,
                              zorder=3)

            key = ('All institutions', orientation)

            if key not in regression_results_mean:
                regression_results_mean[key] = {'Institution': 'All institutions', 'Grain orientation': orientation}

            regression_results_mean[key][f"{config['label']} equation"] = equation
            regression_results_mean[key][f"{config['label']} R2"] = f'${r_squared:.3f}$' if np.isfinite(
                r_squared) else '--'
            regression_results_mean[key][f"{config['label']} CHF"] = f'${zero_flux:.2f}$' if np.isfinite(
                zero_flux) else '--'

        orientation_handles = [
            plt.Line2D([0], [0], color='black', linestyle='-', marker='x', label='Parallel'),
            plt.Line2D([0], [0], color='black', linestyle='--', marker='^', markerfacecolor='white',
                       markeredgecolor='black', label='Perpendicular')
        ]

        ax_flux_mean.set_xlabel('Incident heat flux [kW/m$^2$]')
        ax_flux_mean.set_ylabel(config['ylabel'])
        ax_flux_mean.set_xticks([0] + [int(flux.replace('kW', '')) for flux in cone_flux])
        ax_flux_mean.set_xticklabels(['0'] + [flux.replace('kW', '') for flux in cone_flux])
        ax_flux_mean.set_xlim(left=0)
        ax_flux_mean.set_ylim(0, 1)
        ax_flux_mean.text(0.98, 0.03, r'Error bars: $\pm$1 SD', transform=ax_flux_mean.transAxes, ha='right',
                          va='bottom', fontsize=9)

        legend1 = ax_flux_mean.legend(institution_handles.values(), institution_handles.keys(), loc='upper left',
                                      framealpha=0.25)
        ax_flux_mean.add_artist(legend1)
        ax_flux_mean.legend(handles=orientation_handles, loc='upper center', framealpha=0.25)

        fig_flux_mean.tight_layout()
        fig_flux_mean.savefig(str(base_dir) + f"/Cone/{config['filename'].replace('_vs_Flux', '_mean_vs_Flux')}.{ex}",
                              bbox_inches='tight')
        plt.close(fig_flux_mean)

    # Generate combined calculated and reported inverse-square-root regression table

    regression_table = pd.DataFrame(regression_results.values())

    columns = [
        'Institution',
        'Grain orientation',
        'Calculated equation',
        'Calculated R2',
        'Calculated CHF',
        'Reported equation',
        'Reported R2',
        'Reported CHF'
    ]

    for col in columns:
        if col not in regression_table.columns:
            regression_table[col] = '--'

    regression_table = regression_table[columns].fillna('--')

    latex_string = regression_table.to_latex(index=False, escape=False, header=False, column_format='llcccccc')

    header = (
        '\\hline\n'
        '\\textbf{Institution} & \\textbf{Grain orientation} & '
        '\\multicolumn{3}{c}{\\textbf{Calculated ignition time}} & '
        '\\multicolumn{3}{c}{\\textbf{Reported ignition time}} \\\\\n'
        '\\cline{3-8}\n'
        ' & & '
        '\\textbf{Regression equation} & '
        '\\textbf{$R^2$} & '
        '\\textbf{Critical heat flux (kW/m$^2$)} & '
        '\\textbf{Regression equation} & '
        '\\textbf{$R^2$} & '
        '\\textbf{Critical heat flux (kW/m$^2$)} \\\\\n'
        '\\hline'
    )

    latex_string = latex_string.replace('\\toprule', header)
    latex_string = latex_string.replace('\\bottomrule', '\\hline')

    lines = latex_string.split('\n')
    new_lines = []
    previous_institution = None

    for line in lines:

        if '&' in line and '\\multicolumn' not in line and '\\textbf' not in line and '\\hline' not in line and '\\cline' not in line:
            current_institution = line.split('&')[0].strip()

            if previous_institution is not None and current_institution != previous_institution:
                if current_institution == 'All institutions':
                    new_lines.append('\\hline')
                    new_lines.append('\\noalign{\\vskip 6pt}')
                else:
                    new_lines.append('\\noalign{\\vskip 6pt}')

            previous_institution = current_institution

        new_lines.append(line)

    latex_string = '\n'.join(new_lines)

    with open(str(base_dir) + '/Cone/Cone_Ignition_time_inv_sqrt_regressions.tex', 'w') as f:
        f.write(latex_string)

    print('\nCalculated and reported ignition time inverse square root regressions')
    print(regression_table.to_string(index=False))


# Generate combined calculated and reported inverse-square-root regression table based on mean values
regression_table_mean = pd.DataFrame(regression_results_mean.values())

columns = [
    'Institution',
    'Grain orientation',
    'Calculated equation',
    'Calculated R2',
    'Calculated CHF',
    'Reported equation',
    'Reported R2',
    'Reported CHF'
]

for col in columns:
    if col not in regression_table_mean.columns:
        regression_table_mean[col] = '--'

regression_table_mean = regression_table_mean[columns].fillna('--')

latex_string_mean = regression_table_mean.to_latex(index=False, escape=False, header=False, column_format='llcccccc')

header = (
    '\\hline\n'
    '\\textbf{Institution} & \\textbf{Grain orientation} & '
    '\\multicolumn{3}{c}{\\textbf{Calculated ignition time}} & '
    '\\multicolumn{3}{c}{\\textbf{Reported ignition time}} \\\\\n'
    '\\cline{3-8}\n'
    ' & & '
    '\\textbf{Regression equation} & '
    '\\textbf{$R^2$} & '
    '\\textbf{Critical heat flux (kW/m$^2$)} & '
    '\\textbf{Regression equation} & '
    '\\textbf{$R^2$} & '
    '\\textbf{Critical heat flux (kW/m$^2$)} \\\\\n'
    '\\hline'
)

latex_string_mean = latex_string_mean.replace('\\toprule', header)
latex_string_mean = latex_string_mean.replace('\\bottomrule', '\\hline')

lines = latex_string_mean.split('\n')
new_lines = []
previous_institution = None

for line in lines:

    if '&' in line and '\\multicolumn' not in line and '\\textbf' not in line and '\\hline' not in line and '\\cline' not in line:
        current_institution = line.split('&')[0].strip()

        if previous_institution is not None and current_institution != previous_institution:
            if current_institution == 'All institutions':
                new_lines.append('\\hline')
                new_lines.append('\\noalign{\\vskip 6pt}')
            else:
                new_lines.append('\\noalign{\\vskip 6pt}')

        previous_institution = current_institution

    new_lines.append(line)

latex_string_mean = '\n'.join(new_lines)

with open(str(base_dir) + '/Cone/Cone_Ignition_time_inv_sqrt_regressions_mean.tex', 'w') as f:
    f.write(latex_string_mean)

print('\nCalculated and reported ignition time inverse square root regressions based on mean values')
print(regression_table_mean.to_string(index=False))



#  Back side temperature plots for all unique atmospheres and heating rates (when available)
linestyle = ['--',':','-']
for series in unique_conditions_cone_material:
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    parts = series.split('_')
    material, dev, flux, orient  = parts[:4]
    Cone_subset_paths = [p for p in Cone_Data if dev in p.name and f"{material}_" in p.name and f"_{flux}_{orient}_" in p.name]

    for path in Cone_subset_paths:
        label, color = label_def(path.stem.split('_')[0])
        df = pd.read_csv(path)
        for i in range(1, 4):  # Check for Temperature 1, 2, 3
            temp_col = f'TC back {i} (K)'
            if temp_col in df.columns:
                ax1.plot(df['Time (s)'], df[temp_col], label=label, color=color, linestyle = linestyle[i-1])
            if 'TC Top (K)' in df.columns:
                ax1.plot(df['Time (s)'], df['TC Top (K)'], label=label, color=color, linestyle = '-')


    ax1.set_ylim(bottom=250)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Temperature [K]')
    fig1.tight_layout()
    
    # Get unique (label, style) combinations
    handles, labels = ax1.get_legend_handles_labels()
    unique = {}
    for handle, label in zip(handles, labels):
        # Create a key based on label and visual properties
        key = (label, handle.get_linestyle(), handle.get_color())
        if key not in unique:
            unique[key] = (handle, label)

    unique_handles = [v[0] for v in unique.values()]
    unique_labels = [v[1] for v in unique.values()]
    ax1.legend(unique_handles, unique_labels)

    fig1.savefig(str(base_dir) + '/Cone/Cone_{}_{}_{}_BackT.{}'.format(material, flux,orient,ex))
 
    plt.close(fig1)

#  Back side temperature plots for all unique institutions, atmospheres and heating rates (when available)
linestyle = ['-',':','-.']
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', "#a686c4", '#8c564b']
for idx,set in enumerate(Cone_sets):
    paths_CONE_set = list(DATA_DIR.glob(f"*/{set}_[rR]*.csv"))

    has_temperature_data = False
    for path in paths_CONE_set:
        df = pd.read_csv(path)
        temp_cols = [col for col in ['TC back 1 (K)', 'TC back 2 (K)', 'TC back 3 (K)', 'TC Top (K)'] if col in df.columns]
        if any(df[col].notna().any() for col in temp_cols):
            has_temperature_data = True
            break

    if not has_temperature_data:
        continue

    fig1, ax1 = plt.subplots(figsize=(6, 4))
    color_counter = 0
    Duck,x = label_def(set.split('_')[0])
    Conditions = '_'.join(set.split('_')[2:])

    for path in paths_CONE_set:
        label, color = label_def(path.stem.split('_')[0])
        df = pd.read_csv(path)

        for i in range(1, 4):
            temp_col = f'TC back {i} (K)'
            if temp_col in df.columns:
                ax1.plot(df['Time (s)'], df[temp_col], label=label, color=colors[color_counter], linestyle=linestyle[i-1])

        if 'TC Top (K)' in df.columns:
            ax1.plot(df['Time (s)'], df['TC Top (K)'], label=label, color=colors[color_counter], dashes=[5, 10])

        color_counter = color_counter+1

    ax1.set_ylim(bottom=250, top=1200)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Temperature [K]')

    # Figure title
    ax1.set_title(Duck+"\n"+Conditions)

    fig1.tight_layout()
    fig1.savefig(str(base_dir) + '/Cone/Individual/Cone_{}_BackT.{}'.format(set,ex))

    plt.close(fig1)


# ------------------------------------
#region Gasification plots
# ------------------------------------
# Mass and mass loss rate plots for all unique atmospheres and heating rates (gasification)
for flux in gas_flux: 
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    fig2, ax2 = plt.subplots(figsize=(6, 4))
    Gas_subset_paths = [p for p in Gasification_Data if f"Wood" in p.name and f"_{flux}_" in p.name]
    for path in Gas_subset_paths:
        institute = path.stem.split('_')[0]
        df_raw = pd.read_csv(path)
        df=Calculate_dm_dt(df_raw)
        label, color = label_def(path.stem.split('_')[0])
        area = get_gas_area(path)
        ax1.plot(df['Time (s)'], savgol_filter(df['dm/dt'] / area, 41, 3), '-', label=label, color=color)
        ax2.plot(df['Time (s)'], df['Mass (g)'], '-', label = label, color=color)

    ax1.set_ylim(bottom=0)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')
    fig1.tight_layout()
    handles1, labels1 = ax1.get_legend_handles_labels()
    by_label1 = dict(zip(labels1, handles1))
    ax1.legend(by_label1.values(), by_label1.keys())

    ax2.set_ylim(bottom=0)
    ax2.set_xlabel('Time [s]')
    ax2.set_ylabel('Mass [g]')
    fig2.tight_layout()
    handles2, labels2 = ax2.get_legend_handles_labels()
    by_label2 = dict(zip(labels2, handles2))
    ax2.legend(by_label2.values(), by_label2.keys())

    fig1.savefig(str(base_dir) + '/Cone/Gasification_Wood_{}_MLR.{}'.format(flux,ex))
    fig2.savefig(str(base_dir) + '/Cone/Gasification_Wood_{}_Mass.{}'.format(flux,ex))


    plt.close(fig1)
    plt.close(fig2)




# Plots comparing parallel verus perpendicular
color = {'perpendicular':'black', 'parallel':'red'}
for flux in [30,60]:
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    fig2, ax2 = plt.subplots(figsize=(6, 4))
    Cone_subset_paths = [p for p in Gasification_Data if f"TIFP+UCT_Wood_" in p.name and f"_{flux}kW_hor_" in p.name]
    for path in Cone_subset_paths:
        label = path.stem.split('_')[5]
        df_raw = pd.read_csv(path)
        df = Calculate_dm_dt(df_raw)
        area = get_gas_area(path)
        ax1.plot(df['Time (s)'], savgol_filter(df['dm/dt'] / area, 41, 3), '-', label=label, color=color[label])
        ax2.plot(df['Time (s)'], df['Mass (g)'], '-', label=label, color=color[label])

    ax1.set_ylim(bottom=0)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')
    fig1.tight_layout()
    handles, labels = plt.gca().get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax1.legend(by_label.values(), by_label.keys())
    
    ax2.set_ylim(bottom=0)
    ax2.set_xlabel('Time [s]')
    ax2.set_ylabel('Mass [g]')
    fig2.tight_layout()
    ax2.legend()

    fig1.savefig(str(base_dir) + '/Cone/Gasification_{}_{}kW_{}_MLR_grain.{}'.format(material, flux,orient,ex))
    fig2.savefig(str(base_dir) + '/Cone/Gasification_{}_{}kW_{}_Mass_grain.{}'.format(material, flux,orient,ex))


    plt.close(fig1)
    plt.close(fig2)



#  Back side temperature plots (when available)
color = {'perpendicular':'black', 'parallel':'red'}
for flux in [30,60]:
    fig1, ax1 = plt.subplots(figsize=(6, 4))
    Gas_subset_paths = [p for p in Gasification_Data if f"TIFP+UCT_Wood_" in p.name and f"_{flux}kW_hor_" in p.name]
    for path in Gas_subset_paths:
        label = label_def(path.stem.split('_')[0])[0] +' ' + path.stem.split('_')[5]
        df_raw = pd.read_csv(path)
        df=Calculate_dm_dt(df_raw)
        ax1.plot(df['Time (s)'],df['TC back 1 (K)'],'-', label = label, color=color[path.stem.split('_')[5]])
        ax1.plot(df['Time (s)'],df['TC back 2 (K)'],'-',  color=color[path.stem.split('_')[5]])
        ax1.plot(df['Time (s)'],df['TC back 3 (K)'],'-',  color=color[path.stem.split('_')[5]])
    if flux == 30:
        flux = 40
    Capa_subset_paths = [p for p in Gasification_Data if f"FSRI_" in p.name and f"_{flux}kW_" in p.name]
    for path in Capa_subset_paths:
        label = label_def(path.stem.split('_')[0])[0] +' '
        df_raw = pd.read_csv(path)
        df=Calculate_dm_dt(df_raw)
        ax1.plot(df['Time (s)'],df['TC back 1 (K)'],'-', label = label, color='#aec7e8')
        ax1.plot(df['Time (s)'],df['TC Top (K)'],':', label = label + 'Top', color="#bcbd22")


    ax1.set_ylim(bottom=280)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Surface Temperature [K]')
    fig1.tight_layout()
    handles, labels = plt.gca().get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax1.legend(by_label.values(), by_label.keys())
    

    fig1.savefig(str(base_dir) + '/Cone/Gasification_{}_{}_{}_BackT.{}'.format(material, flux,orient,ex))
    
    plt.close(fig1)


#  Back side temperature plots for all unique institutions, atmospheres and heating rates (when available)
linestyle = ['-',':','-.']
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', "#a686c4", '#8c564b']

for idx,set in enumerate(Gas_sets):
    paths_Gas_set = list(DATA_DIR.glob(f"*/{set}_[rR]*.csv"))

    has_temperature_data = False
    for path in paths_Gas_set:
        df = pd.read_csv(path)
        temp_cols = [col for col in ['TC back 1 (K)', 'TC back 2 (K)', 'TC back 3 (K)', 'TC Top (K)'] if col in df.columns]
        if any(df[col].notna().any() for col in temp_cols):
            has_temperature_data = True
            break

    if not has_temperature_data:
        continue

    fig1, ax1 = plt.subplots(figsize=(6, 4))
    color_counter = 0
    Duck,x = label_def(set.split('_')[0])
    Conditions = '_'.join(set.split('_')[2:])

    for path in paths_Gas_set:
        label, color = label_def(path.stem.split('_')[0])
        df = pd.read_csv(path)

        for i in range(1, 4):
            temp_col = f'TC back {i} (K)'
            if temp_col in df.columns:
                ax1.plot(df['Time (s)'], df[temp_col], label=label, color=colors[color_counter], linestyle=linestyle[i-1])

        if 'TC Top (K)' in df.columns:
            ax1.plot(df['Time (s)'], df['TC Top (K)'], label=label, color=colors[color_counter], dashes=[1, 1])

        color_counter = color_counter+1

    ax1.set_ylim(bottom=250, top=1200)
    ax1.set_xlabel('Time [s]')
    ax1.set_ylabel('Temperature [K]')

    # Figure title
    ax1.set_title(Duck+"\n"+Conditions)

    fig1.tight_layout()
    fig1.savefig(str(base_dir) + '/Cone/Individual/Gasification_{}_BackT.{}'.format(set,ex))

    plt.close(fig1)


# plot average per Gas_set (unique institutions, unique material, unique conditions)
for idx,set in enumerate(Gas_sets):
    fig, ax = plt.subplots(figsize=(6, 4))
    df_average = average_Gas_series(set)

    Duck, color = label_def(set.split('_')[0])
    Conditions = '_'.join(set.split('_')[2:])
    institute = set.split('_')[0]
    # plot average
    # Plot mass (left y-axis)
    paths_Gas_set = list(DATA_DIR.glob(f"*/{set}_[rR]*.csv"))
    area = get_gas_area(paths_Gas_set[0])
    ax.plot(df_average['Time (s)'], savgol_filter(df_average['dm/dt']/area,41,3),
                        label='average MLR', color='limegreen')
    ax.fill_between(df_average['Time (s)'], 
                         savgol_filter((df_average['dm/dt']-2*df_average['unc dm/dt'])/area,41,3),
                         savgol_filter((df_average['dm/dt']+2*df_average['unc dm/dt'])/area,41,3),
                         color='limegreen', alpha = 0.3)


    #plot individual
    for path in paths_Gas_set:
        df_raw = pd.read_csv(path)
        df=Calculate_dm_dt(df_raw)
        ax.plot(df['Time (s)'],savgol_filter(df['dm/dt']/area,41,3), '-',color ='black',linewidth=0.2)

    # Set lower limits of both y-axes to 0
    ax.set_ylim(bottom=0)

    # Axes labels
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Mass loss rate [g s$^{-1}$ m$^{-2}$]')

    # Figure title
    plt.title(Duck+"\n"+Conditions)

    # Legend
    fig.legend()

    fig.tight_layout()
    plt.savefig(str(base_dir) + f'/Cone/Average/{set}.{ex}')
    plt.close(fig)

# Generate LaTeX appendix with individual laboratory gasification MLR plots,
# automatically grouped by incident heat flux.
average_dir = base_dir / 'Cone' / 'Average'
groups = {}

for path in average_dir.glob('*.pdf'):
    if '_Gasification_' not in path.stem and '_CAPA_' not in path.stem:
        continue
    match = re.search(r'_(\d+)kW(?:_|$)', path.stem)
    if match:
        groups.setdefault(int(match.group(1)), []).append(path)

lines = []

for flux, paths in sorted(groups.items()):
    lines.append(rf'\subsubsection{{External heat flux: {flux} kW/m$^2$}}')

    for i, path in enumerate(sorted(paths)):
        lines += [
            r'\begin{minipage}{0.48\textwidth}',
            rf'\includegraphics[width=\linewidth]{{{Average_dir.as_posix()}/{path.name}}}',
            r'\end{minipage}',
            r'\hfill' if i % 2 == 0 else r'\par\noindent'
        ]

    lines.append(r'\vspace{0.3cm}')

(base_dir / 'Cone' / 'Gasification_Appendix_Average_MLR.tex').write_text('\n'.join(lines))


#-----------------------------------------------
# region generate latex table values of interest
#-----------------------------------------------

# Add sorting columns
Average_values['heating_rate'] = Average_values['conditions'].apply(extract_heating_rate)
Average_values['atmosphere'] = Average_values['conditions'].apply(extract_atmosphere)
Average_values['condition_key'] = Average_values['conditions']

# Sort by atmosphere, then heating rate, then Duck (institution)
final_table_sorted = Average_values.sort_values(['atmosphere', 'heating_rate', 'Duck'])



# Format ignition time
final_table_sorted['ignition_calculated_formatted'] = final_table_sorted.apply(
    lambda row: format_ignition(row['ignition time calculated'], row['std ignition time calculated']),
    axis=1
)

final_table_sorted['ignition_reported_formatted'] = final_table_sorted.apply(
    lambda row: '-' if pd.isna(row['ignition time reported']) else format_ignition(row['ignition time reported'], row['std ignition time reported']),
    axis=1
)

# Format HOC total
final_table_sorted['HOC_formatted'] = final_table_sorted.apply(
    lambda row: format_regular(row['HOC'], row['std HOC']),
    axis=1
)


def format_cone_conditions_without_grain(conditions):
    if isinstance(conditions, list):
        parts = conditions.copy()
    else:
        parts = str(conditions).replace('_', ' ').split(', ')

    parts = [p for p in parts if p.lower() not in ['parallel', 'perpendicular']]
    return ', '.join(parts)


def format_cone_grain_orientation(conditions):
    text = ', '.join(conditions) if isinstance(conditions, list) else str(conditions)

    if 'perpendicular' in text.lower():
        return 'Perpendicular'

    if 'parallel' in text.lower():
        return 'Parallel'

    return 'Perpendicular$^*$'


final_table_sorted['conditions_formatted'] = final_table_sorted['conditions'].apply(format_cone_conditions_without_grain)
final_table_sorted['grain_orientation_formatted'] = final_table_sorted['conditions'].apply(format_cone_grain_orientation)

# Select and rename columns for the table
columns_to_keep = [
    'Duck',
    'conditions_formatted',
    'grain_orientation_formatted',
    'ignition_reported_formatted',
    'ignition_calculated_formatted',
    'HOC_formatted',
    'condition_key'
]

final_latex_table = final_table_sorted[columns_to_keep].copy()

final_latex_table.columns = [
    'Institution',
    'Conditions',
    'Grain orientation',
    'Ignition time reported (s)',
    'Ignition time calculated (s)',
    'HOC (kJ/g)',
    'condition_key'
]

# Generate LaTeX without header; custom header is inserted below
latex_string = final_latex_table.to_latex(
    index=False,
    escape=False,
    header=False,
    column_format='llcccc',
    columns=[
        'Institution',
        'Conditions',
        'Grain orientation',
        'Ignition time reported (s)',
        'Ignition time calculated (s)',
        'HOC (kJ/g)'
    ]
)

# Custom two-line header
header = (
    '\\hline\n'
    '\\textbf{Institution} & '
    '\\textbf{Conditions} & '
    '\\textbf{Grain orientation} & '
    '\\textbf{Ignition time} & '
    '\\textbf{Ignition time} & '
    '\\textbf{HOC} \\\\\n'
    ' & '
    ' & '
    ' & '
    '\\textbf{reported (s)} & '
    '\\textbf{calculated (s)} & '
    '\\textbf{(kJ/g)} \\\\\n'
    '\\hline'
)

latex_string = latex_string.replace('\\toprule', header)
latex_string = latex_string.replace('\\bottomrule', '\\hline')

# Add footnote
latex_string = latex_string.replace(
    '\\end{tabular}',
    '\\end{tabular}\n\\\\\n$^*$ Perpendicular grain orientation assumed when not explicitly specified in the original dataset filenames.'
)

# Add blank lines between different condition groups
lines = latex_string.split('\n')
new_lines = []
prev_flux = None

condition_keys = final_latex_table['condition_key'].tolist()
data_row_index = 0

for line in lines:

    # Data rows only
    if (
        '&' in line
        and '\\textbf' not in line
        and '\\hline' not in line
    ):

        current_condition_key = condition_keys[data_row_index]

        if isinstance(current_condition_key, list):
            current_flux = current_condition_key[0]
        else:
            current_flux = current_condition_key.split('_')[0]

        if prev_flux is not None and current_flux != prev_flux:
            new_lines.append('\\noalign{\\vskip 6pt}')

        prev_flux = current_flux
        data_row_index += 1

    new_lines.append(line)

latex_string = '\n'.join(new_lines)

# print('\nInstitution label mapping:')
#
# institutions = sorted([
#     p.name for p in DATA_DIR.iterdir()
#     if p.is_dir() and 'TEMPLATE' not in p.name
# ])
#
# for lab in institutions:
#     label, color = label_def(lab)
#     print(f'{lab} -> {label}')

# Save to file
with open(str(base_dir) + f'/Cone/Cone_Values.tex', 'w') as f:
    f.write(latex_string)

# =============================================================================
# ASTM E1354 repeatability assessment
# =============================================================================

required_columns = [
    'Duck', 'conditions', 'condition_key',
    'ignition time calculated', 'std ignition time calculated',
    'ignition time reported', 'std ignition time reported',
    'HOC', 'std HOC'
]

missing_columns = [col for col in required_columns if col not in final_table_sorted.columns]

if missing_columns:
    raise KeyError(f'Missing columns for ASTM repeatability table: {missing_columns}')

astm_table = final_table_sorted.copy()

astm_table['conditions_formatted'] = astm_table['conditions'].apply(format_cone_conditions_without_grain)
astm_table['grain_orientation_formatted'] = astm_table['conditions'].apply(format_cone_grain_orientation)
astm_table['heat_flux'] = astm_table['conditions_formatted'].str.extract(r'(\d+)\s*kW', expand=False)

astm_table['r_exp_tig_calculated'] = 2.8 * astm_table['std ignition time calculated']
astm_table['r_ASTM_tig_calculated'] = 4.1 + 0.125 * astm_table['ignition time calculated']
astm_table['tig_calculated_passed'] = np.where(
    astm_table['r_exp_tig_calculated'].isna() | astm_table['r_ASTM_tig_calculated'].isna(),
    'N/A',
    np.where(astm_table['r_exp_tig_calculated'] <= astm_table['r_ASTM_tig_calculated'], 'Yes', 'No')
)

astm_table['r_exp_tig_reported'] = 2.8 * astm_table['std ignition time reported']
astm_table['r_ASTM_tig_reported'] = 4.1 + 0.125 * astm_table['ignition time reported']
astm_table['tig_reported_passed'] = np.where(
    astm_table['r_exp_tig_reported'].isna() | astm_table['r_ASTM_tig_reported'].isna(),
    'N/A',
    np.where(astm_table['r_exp_tig_reported'] <= astm_table['r_ASTM_tig_reported'], 'Yes', 'No')
)

astm_table['r_exp_HOC'] = 2.8 * astm_table['std HOC']
astm_table['r_ASTM_HOC'] = 1.23 + 0.050 * astm_table['HOC']
astm_table['HOC_passed'] = np.where(
    astm_table['r_exp_HOC'].isna() | astm_table['r_ASTM_HOC'].isna(),
    'N/A',
    np.where(astm_table['r_exp_HOC'] <= astm_table['r_ASTM_HOC'], 'Yes', 'No')
)

astm_table['tig_calculated_formatted'] = astm_table.apply(
    lambda row: f"${row['ignition time calculated']:.1f} \\pm {row['std ignition time calculated']:.1f}$"
    if pd.notna(row['ignition time calculated']) and pd.notna(row['std ignition time calculated']) else '--',
    axis=1
)

astm_table['tig_reported_formatted'] = astm_table.apply(
    lambda row: f"${row['ignition time reported']:.1f} \\pm {row['std ignition time reported']:.1f}$"
    if pd.notna(row['ignition time reported']) and pd.notna(row['std ignition time reported']) else '--',
    axis=1
)

astm_table['HOC_formatted'] = astm_table.apply(
    lambda row: f"${row['HOC']:.1f} \\pm {row['std HOC']:.1f}$"
    if pd.notna(row['HOC']) and pd.notna(row['std HOC']) else '--',
    axis=1
)

astm_table['r_exp_tig_calculated_formatted'] = astm_table['r_exp_tig_calculated'].apply(lambda value: f"${value:.1f}$" if pd.notna(value) else '--')
astm_table['r_ASTM_tig_calculated_formatted'] = astm_table['r_ASTM_tig_calculated'].apply(lambda value: f"${value:.1f}$" if pd.notna(value) else '--')
astm_table['r_exp_tig_reported_formatted'] = astm_table['r_exp_tig_reported'].apply(lambda value: f"${value:.1f}$" if pd.notna(value) else '--')
astm_table['r_ASTM_tig_reported_formatted'] = astm_table['r_ASTM_tig_reported'].apply(lambda value: f"${value:.1f}$" if pd.notna(value) else '--')
astm_table['r_exp_HOC_formatted'] = astm_table['r_exp_HOC'].apply(lambda value: f"${value:.1f}$" if pd.notna(value) else '--')
astm_table['r_ASTM_HOC_formatted'] = astm_table['r_ASTM_HOC'].apply(lambda value: f"${value:.1f}$" if pd.notna(value) else '--')

columns_to_keep = [
    'Duck',
    'heat_flux',
    'grain_orientation_formatted',
    'tig_calculated_formatted',
    'r_exp_tig_calculated_formatted',
    'r_ASTM_tig_calculated_formatted',
    'tig_calculated_passed',
    'tig_reported_formatted',
    'r_exp_tig_reported_formatted',
    'r_ASTM_tig_reported_formatted',
    'tig_reported_passed',
    'HOC_formatted',
    'r_exp_HOC_formatted',
    'r_ASTM_HOC_formatted',
    'HOC_passed',
    'condition_key'
]

final_astm_table = astm_table[columns_to_keep].copy()

final_astm_table.columns = [
    'Institution',
    'Heat flux',
    'Grain',
    'tig calculated',
    'r_exp_tig calculated',
    'r_ASTM_tig calculated',
    'tig calculated passed',
    'tig reported',
    'r_exp_tig reported',
    'r_ASTM_tig reported',
    'tig reported passed',
    'HOC',
    'r_exp_HOC',
    'r_ASTM_HOC',
    'HOC passed',
    'condition_key'
]

latex_string = final_astm_table.to_latex(
    index=False,
    escape=False,
    header=False,
    column_format='lrlcccccccccccc',
    columns=[
        'Institution',
        'Heat flux',
        'Grain',
        'tig calculated',
        'r_exp_tig calculated',
        'r_ASTM_tig calculated',
        'tig calculated passed',
        'tig reported',
        'r_exp_tig reported',
        'r_ASTM_tig reported',
        'tig reported passed',
        'HOC',
        'r_exp_HOC',
        'r_ASTM_HOC',
        'HOC passed'
    ]
)

header = (
    '\\hline\n'
    '\\textbf{Institution} & \\textbf{Heat flux} & \\textbf{Grain} & '
    '\\multicolumn{4}{c}{\\textbf{Calculated $t_{\\mathrm{ig}}$}} & '
    '\\multicolumn{4}{c}{\\textbf{Reported $t_{\\mathrm{ig}}$}} & '
    '\\multicolumn{4}{c}{\\textbf{HOC}} \\\\\n'
    '\\cline{4-15}\n'
    ' & \\textbf{(kW/m$^2$)} & & '
    '\\textbf{(s)} & '
    '$\\boldsymbol{r_{\\mathrm{exp},t_{\\mathrm{ig}}}}$ & '
    '$\\boldsymbol{r_{\\mathrm{ASTM},t_{\\mathrm{ig}}}}$ & '
    '\\textbf{passed} & '
    '\\textbf{(s)} & '
    '$\\boldsymbol{r_{\\mathrm{exp},t_{\\mathrm{ig}}}}$ & '
    '$\\boldsymbol{r_{\\mathrm{ASTM},t_{\\mathrm{ig}}}}$ & '
    '\\textbf{passed} & '
    '\\textbf{(kJ/g)} & '
    '$\\boldsymbol{r_{\\mathrm{exp,HOC}}}$ & '
    '$\\boldsymbol{r_{\\mathrm{ASTM,HOC}}}$ & '
    '\\textbf{passed} \\\\\n'
    '\\hline'
)

latex_string = latex_string.replace('\\toprule', header)
latex_string = latex_string.replace('\\bottomrule', '\\hline')

lines = latex_string.split('\n')
condition_keys = final_astm_table['condition_key'].tolist()

new_lines = []
previous_flux = None
data_row_index = 0

for line in lines:

    if '&' in line and '\\textbf' not in line and '\\boldsymbol' not in line and '\\multicolumn' not in line and '\\hline' not in line and '\\cline' not in line:

        current_condition_key = condition_keys[data_row_index]

        if isinstance(current_condition_key, list):
            current_flux = current_condition_key[0]
        else:
            current_flux = str(current_condition_key).split('_')[0]

        if previous_flux is not None and current_flux != previous_flux:
            new_lines.append('\\noalign{\\vskip 6pt}')

        previous_flux = current_flux
        data_row_index += 1

    new_lines.append(line)

latex_string = '\n'.join(new_lines)

latex_string = latex_string.replace(
    '\\end{tabular}',
    '\\end{tabular}\n\\\\\n$^*$ Perpendicular grain orientation assumed when not explicitly specified in the original dataset filenames.'
)

with open(str(base_dir) + '/Cone/Cone_ASTM_Repeatability.tex', 'w') as f:
    f.write(latex_string)

# =============================================================================
# ASTM E1354 repeatability summary
# =============================================================================

summary_table = pd.DataFrame({
    'Quantity': [
        'Ignition time calculated',
        'Ignition time reported',
        'Heat of combustion',
        'Both calculated ignition time and HOC',
        'Both reported ignition time and HOC'
    ],
    'Passed': [
        (astm_table['tig_calculated_passed'] == 'Yes').sum(),
        (astm_table['tig_reported_passed'] == 'Yes').sum(),
        (astm_table['HOC_passed'] == 'Yes').sum(),
        ((astm_table['tig_calculated_passed'] == 'Yes') & (astm_table['HOC_passed'] == 'Yes')).sum(),
        ((astm_table['tig_reported_passed'] == 'Yes') & (astm_table['HOC_passed'] == 'Yes')).sum()
    ],
    'Total': [
        astm_table['tig_calculated_passed'].isin(['Yes', 'No']).sum(),
        astm_table['tig_reported_passed'].isin(['Yes', 'No']).sum(),
        astm_table['HOC_passed'].isin(['Yes', 'No']).sum(),
        (astm_table['tig_calculated_passed'].isin(['Yes', 'No']) & astm_table['HOC_passed'].isin(['Yes', 'No'])).sum(),
        (astm_table['tig_reported_passed'].isin(['Yes', 'No']) & astm_table['HOC_passed'].isin(['Yes', 'No'])).sum()
    ]
})

summary_table['Fraction'] = summary_table.apply(lambda row: f'{100*row["Passed"]/row["Total"]:.1f} \\%' if row['Total'] > 0 else '--', axis=1)

summary_latex = summary_table.to_latex(index=False, escape=False, column_format='lccc')

summary_latex = summary_latex.replace('\\toprule', '\\hline')
summary_latex = summary_latex.replace('\\midrule', '\\hline')
summary_latex = summary_latex.replace('\\bottomrule', '\\hline')

for col in ['Quantity', 'Passed', 'Total', 'Fraction']:
    summary_latex = summary_latex.replace(col, '\\textbf{' + col + '}')

with open(str(base_dir) + '/Cone/Cone_ASTM_Repeatability_Summary.tex', 'w') as f:
    f.write(summary_latex)

# =============================================================================
# Comparison to MaCFP2 reported ranges
# =============================================================================

macfp2_ranges = {
    '25': {'tig': '99--148', 'HOC': '22.0--24.9'},
    '50': {'tig': '24--28', 'HOC': '24.2--24.8'},
    '60--65': {'tig': '12--30', 'HOC': '22.3--26.1'}
}

def format_relative_range(values):
    values = pd.to_numeric(values, errors='coerce').dropna()
    if values.empty:
        return '--'
    low, high = values.min(), values.max()
    return f'{low:.1f}--{high:.1f} ({200 * (high - low) / (high + low):.1f}\\%)'

def format_macfp2_range(interval):
    low, high = map(float, interval.split('--'))
    return f'{interval} ({200 * (high - low) / (high + low):.1f}\\%)'

comparison_rows = []

for heat_flux_label, macfp4_flux in [('25', 25), ('50', 50), ('60--65', 60)]:
    subset = astm_table[pd.to_numeric(astm_table['heat_flux'], errors='coerce') == macfp4_flux]

    tig_calculated_values = subset['ignition time calculated'].dropna()
    tig_reported_values = subset['ignition time reported'].dropna()
    hoc_values = subset['HOC'].dropna()

    comparison_rows.append({
        'Heat flux': heat_flux_label,
        'MaCFP 4 calculated tig': format_relative_range(tig_calculated_values),
        'MaCFP 4 reported tig': format_relative_range(tig_reported_values),
        'MaCFP 2 tig': format_macfp2_range(macfp2_ranges[heat_flux_label]['tig']),
        'MaCFP 4 HOC': format_relative_range(hoc_values),
        'MaCFP 2 HOC': format_macfp2_range(macfp2_ranges[heat_flux_label]['HOC'])
    })

comparison_table = pd.DataFrame(comparison_rows)

comparison_latex = comparison_table.to_latex(
    index=False,
    escape=False,
    header=False,
    column_format='lccccc'
)

header = (
    '\\hline\n'
    '\\textbf{Heat flux} & '
    '\\multicolumn{3}{c}{\\textbf{Average (lab) $t_{\\mathrm{ig}}$ [s]}} & '
    '\\multicolumn{2}{c}{\\textbf{Average (lab) HOC [kJ g$^{-1}$]}} \\\\\n'
    '\\cline{2-6}\n'
    '\\textbf{[kW m$^{-2}$]} & '
    '\\textbf{MaCFP 4 calculated} & '
    '\\textbf{MaCFP 4 reported} & '
    '\\textbf{MaCFP 2} & '
    '\\textbf{MaCFP 4} & '
    '\\textbf{MaCFP 2} \\\\\n'
    '\\hline'
)

comparison_latex = comparison_latex.replace('\\toprule', header)
comparison_latex = comparison_latex.replace('\\bottomrule', '\\hline')

with open(str(base_dir) + '/Cone/Cone_MaCFP2_Range_Comparison.tex', 'w') as f:
    f.write(comparison_latex)


# print('\nASTM E1354 repeatability assessment')
# print(final_astm_table.drop(columns='condition_key').to_string(index=False))

# print('\nASTM repeatability summary')
# print(summary_table.to_string(index=False))

print('\nComparison to MaCFP2 reported ranges')
print(comparison_table.to_string(index=False))