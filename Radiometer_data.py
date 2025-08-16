import scrape.merra_scraping as download
import xarray as xr
import pandas as pd
import numpy as np
from credentials import get_month, username, password
import csv
import matplotlib.pyplot as plt
from datetime import datetime

def to_datetime(date):
    """
    Converts a numpy datetime64 object to a python datetime object 
    Input:
      date - a np.datetime64 object
    Output:
      DATE - a python datetime object
    """
    timestamp = ((date - np.datetime64('1970-01-01T00:00:00'))
                 / np.timedelta64(1, 's'))
    return datetime.utcfromtimestamp(timestamp)

file_path = 'files/ZENITH_220728_193007.IWV.NC'
ds = xr.open_dataset(file_path, engine="netcdf4")
ds.info()
time = ds['time'].values
iwv = ds['IWV'].values
array = np.zeros(len(time))

date = pd.to_datetime(time[0], unit = 's', utc = True)
print(f'Date: {date.date()}')
for i in range(len(time)):
    date = pd.to_datetime(time[i], unit = 's', utc = True)
    array[i] = iwv[i]

loc = [
    ('VLA', 34.0787492, -107.6177275),
]
download.dowload_data(
    username, 
    password, 
    [date.year],
    [get_month(date.month)], 
    ['TQV'],
    loc
)

date_str = f'{date.year}{date.month:02d}{date.day:02d}'
ds = xr.open_dataset(f'temp/TQV/VLA/MERRA2_400.inst1_2d_asm_Nx.{date_str}.nc4', engine="netcdf4")
variable = list(ds.keys())[0]             
MERRA_PWV = ds[variable].values[date.hour, 0, 0]
ds.close()

RAD_PWV = array.mean()
DIF_RAD = np.abs((RAD_PWV-MERRA_PWV)/RAD_PWV)*100
print(f'\nAvg: {array.mean()}, Std: {array.std()}')

with open('results_radiometer.csv', 'w', newline='') as table:
    csv_writer = csv.writer(table)
    csv_writer.writerow(['Date','Hour','DIF_RAD'])
    csv_writer.writerow([f'{date_str}',f'{date.hour}',f'{DIF_RAD}'])

# Read oppacity data
file_path = 'files/ZENITH_220728_193007.SPC.NC'
ds = xr.open_dataset(file_path, engine="netcdf4")
ds.info()

freq = ds['Freq'].values
tb_map = ds['TBs'].values
time = ds['time'].values

date = time[0]
date = to_datetime(date)
print(date)
date = f'{date.year}-{date.month:02d}-{date.day:02d}'

plt.plot(freq, tb_map[0])
plt.title(f'Radiometer tipping ({date})')
plt.xlabel('Frequency (GHz)')
plt.ylabel('Brightness Temperature (K)')
plt.savefig('radiometer_tip.png', dpi=300)
    
