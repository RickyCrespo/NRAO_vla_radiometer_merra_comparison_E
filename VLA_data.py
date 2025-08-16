import csv
from datetime import datetime
import numpy as np
import scrape.merra_scraping as download
import os
import xarray as xr
from credentials import get_month, username, password

dates = {}
years = []
months = []
field_id = ['TQV']
DEBUG = False

# Define VLA PWV values
with open('complete.database.csv', 'r', newline='') as table:
    csv_reader = csv.reader(table)

    val = 0
    VLA = {}
    print('\nVLA')
    print('----------------------')
    for row in csv_reader:
        date = row[0]
        try:
            dt_vl = datetime.strptime(date, "%Y-%m-%d-%Hh-%Mm")
            if (val == 0 or val != date):
                date_key = f'{dt_vl.year}{dt_vl.month:02d}{dt_vl.day:02d}'
                if dt_vl.year not in dates:
                    dates[dt_vl.year] = []
                if get_month(dt_vl.month) not in dates[dt_vl.year]:
                    dates[dt_vl.year].append(get_month(dt_vl.month))
                print(f"Date: {date_key}, Hour: {dt_vl.hour}, PWV: {row[30]}")
                if date_key not in VLA:
                    VLA[date_key] = {}
                VLA[date_key][dt_vl.hour] = np.float32(row[30])
                val = date
        except ValueError:
            continue

# Download MERRA-2 data
for y, m in dates.items():
    if y not in years:
        years.append(y)
    if m not in months:
        months = m
    
    print(y, m)

if DEBUG == False:
    loc = [
        ('VLA', 34.0787492, -107.6177275),
    ]
    download.dowload_data(
        username, 
        password, 
        years,
        months, 
        field_id,
        loc
    )

# Define MERRA-2 PWV values
MERRA = {}
print('\nMERRA-2')
print('----------------------')
for date, pwv in VLA.items():
    for hour, pwv in pwv.items():
        ds = xr.open_dataset(f'temp/TQV/VLA/MERRA2_400.inst1_2d_asm_Nx.{date}.nc4', engine="netcdf4")
        variable = list(ds.keys())[0]             
        values = ds[variable].values
        ds.close()
        print(f'Date: {date}, Hour: {hour}, PWV: {values[hour, 0, 0]}')
        if date not in MERRA:
            MERRA[date] = {}
        MERRA[date][hour] = values[hour, 0, 0]


# Compare values and save to CSV
with open('results_vla.csv', 'w', newline='') as table:
    csv_writer = csv.writer(table)
    csv_writer.writerow(['Date','Hour','DIF_VLA'])
    for date, pwv in VLA.items():
        for hour, pwv in pwv.items():
            DIF_VLA = np.abs((MERRA[date][hour]-VLA[date][hour])/VLA[date][hour])*100
            csv_writer.writerow([f'{date}',f'{hour:02d}',f'{DIF_VLA}'])