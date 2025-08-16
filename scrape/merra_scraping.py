# Imports
import os
import numpy as np
from calendar import monthrange
from scrape.opendap_download.multi_processing_download import DownloadManager
import time
import subprocess
import shutil

def delete_data(field_id):
    git_root = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()
    for i in range(len(field_id)):
        field = f'{git_root}/temp/{field_id[i]}'
        if os.path.isdir(field):
            shutil.rmtree(field)

def dowload_data(username, password, years, months, field_id, locs, debug = False):
    ####### INPUTS - CHANGE THESE #########
    database_name = 'M2I1NXASM' # Name of database in which field is stored, can be looked up by ID here: https://gmao.gsfc.nasa.gov/pubs/docs/Bosilovich785.pdf 
    database_id = 'inst1_2d_asm_Nx' # ID of database database in which field is stored, also can be looked up by ID here: https://gmao.gsfc.nasa.gov/pubs/docs/Bosilovich785.pdf 
    conversion_function = lambda x: x - 273.15 # Unit conversion function to be applied to daily data. Here is the unit conversion for temperature from Kelvin to Celsius. 
    aggregator = 'mean' # Method by which data will be aggregated over days and weeks. Can be "sum", "mean", "min", or "max" (for example, mean will download hourly data, mean daily data, and mean weekly data)

    ####### CONSTANTS - DO NOT CHANGE BELOW THIS LINE #######
    lat_coords = np.arange(0, 361, dtype=int)
    lon_coords = np.arange(0, 576, dtype=int)
    database_url = 'https://goldsmr4.gesdisc.eosdis.nasa.gov/opendap/MERRA2/' + database_name + '.5.12.4/'
    NUMBER_OF_CONNECTIONS = 5

    ####### DOWNLOAD DATA #########
    # Translate lat/lon into coordinates that MERRA-2 understands
    def translate_lat_to_geos5_native(latitude):
        """
        The source for this formula is in the MERRA2 
        Variable Details - File specifications for GEOS pdf file.
        The Grid in the documentation has points from 1 to 361 and 1 to 576.
        The MERRA-2 Portal uses 0 to 360 and 0 to 575.
        latitude: float Needs +/- instead of N/S
        """
        return ((latitude + 90) / 0.5)

    def translate_lon_to_geos5_native(longitude):
        """See function above"""
        return ((longitude + 180) / 0.625)

    def find_closest_coordinate(calc_coord, coord_array):
        """
        Since the resolution of the grid is 0.5 x 0.625, the 'real world'
        coordinates will not be matched 100% correctly. This function matches 
        the coordinates as close as possible. 
        """
        # np.argmin() finds the smallest value in an array and returns its
        # index. np.abs() returns the absolute value of each item of an array.
        # To summarize, the function finds the difference closest to 0 and returns 
        # its index. 
        index = np.abs(coord_array-calc_coord).argmin()
        return coord_array[index]

    def translate_year_to_file_number(year, month):
        """
        The file names consist of a number and a meta data string. 
        The number changes over the years. 1980 until 1991 it is 100, 
        1992 until 2000 it is 200, 2001 until 2010 it is 300 
        and from 2011 until now it is 400.

        Files that have been reprocessed have a number 401. For all datasets, these dates are:
        1. June-September 2021
        2. September 2020

        For specific reprocessed dates for other specific datasets, consult
        https://disc.gsfc.nasa.gov/information/documents?title=Records%20of%20MERRA-2%20Data%20Reprocessing%20and%20Service%20Changes
        """
        file_number = ''

        '''Validate whether the data has been reprocessed for the specified date.'''
        if((month >= 6 and month <= 9) and year == 2021):
            reprocessed = True
        elif(month == 9 and year == 2020):
            reprocessed = True
        else:
            reprocessed = False

        '''Set file number.'''
        if year >= 1980 and year < 1992:
            file_number = '100'
        elif year >= 1992 and year < 2001:
            file_number = '200'
        elif year >= 2001 and year < 2011:
            file_number = '300'
        elif year >= 2011 and not reprocessed:
            file_number = '400'
        elif reprocessed == True:
            file_number = '401'
        else:
            raise Exception('The specified year is out of range.')
        return file_number

    def generate_url_params(parameter, time_para, lat_para, lon_para):
        """Creates a string containing all the parameters in query form"""
        parameter = map(lambda x: x + time_para, parameter)
        parameter = map(lambda x: x + lat_para, parameter)
        parameter = map(lambda x: x + lon_para, parameter)
        return ','.join(parameter)
        
    def generate_download_links(download_years, base_url, dataset_name, url_params):
        """
        Generates the links for the download. 
        download_years: The years you want to download as array. 
        dataset_name: The name of the data set. For example tavg1_2d_slv_Nx
        """
        urls = []
        for y in download_years: 
            y_str = str(y)
            for m in months:
                m = m.value
                file_num = translate_year_to_file_number(y, m)
                m_str = str(m).zfill(2)
                _, nr_of_days = monthrange(y, m)
                for d in range(1,nr_of_days+1):
                    d_str = str(d).zfill(2)
                    # Create the file name string
                    file_name = 'MERRA2_{num}.{name}.{y}{m}{d}.nc4'.format(
                        num=file_num, name=dataset_name, 
                        y=y_str, m=m_str, d=d_str)
                    # Create the query
                    query = '{base}{y}/{m}/{name}.nc4?{params}'.format(
                        base=base_url, y=y_str, m=m_str, 
                        name=file_name, params=url_params)
                    urls.append(query)
        return urls
    
    def validate(field, download_manager):
        print('\n/----------------------------')
        print('VALIDATING...')
        valid = True
        
        # Automatically get the Git root directory
        git_root = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip()

        # Build the full path to the DATASET directory
        dir = os.path.join(git_root, 'temp')
    
        param_dir = f'{dir}/{name}/{locs[0][0]}'
        date = []

        for item in os.listdir(param_dir):
            file_size = os.path.getsize(f'{param_dir}/{item}')
            if(file_size < 4000):
                date.append([item[27:31], item[31:33], item[33:35]])
                valid = False
                os.remove(f'{param_dir}/{item}')
        
        urls = []
        for d in date:
            y_str = str(d[0])
            file_num = translate_year_to_file_number(int(d[0]), int(d[1]))  
            m_str = str(d[1]).zfill(2)
            _, nr_of_days = monthrange(int(d[0]), int(d[1]))
            d_str = str(d[2]).zfill(2)
            # Create the file name string
            file_name = 'MERRA2_{num}.{name}.{y}{m}{d}.nc4'.format(
                num=file_num, name=database_id, 
                y=y_str, m=m_str, d=d_str)
            # Create the query
            query = '{base}{y}/{m}/{name}.nc4?{params}'.format(
                base=database_url, y=y_str, m=m_str, 
                name=file_name, params=parameter)
            urls.append(query)

        # State
        print(valid)

        if valid == False:

            download_manager.download_urls = urls
            download_manager.start_download(NUMBER_OF_CONNECTIONS)
            return validate(field, download_manager)
        else:
            return 0

    print('DOWNLOADING DATA FROM MERRA')
    print('Predicted time: ' + str(len(years)*len(locs)*6) + ' minutes')
    print('=====================')

    if debug == False:
        delete_data(field_id)
    
    for name in field_id: # Add file download validation
        for loc, lat, lon in locs:
            print(f'loc: {loc}, lat: {lat}, lon: {lon}')
            print('Downloading ' + str(name) + ' data for ' + loc)

            # Prepare download path
            download_path = os.path.join('temp', str(name), loc)
            if not os.path.exists(download_path):
                os.makedirs(download_path)
                print(f"📁 Created download folder: {download_path}")
            else:
                print(f"📂 Using existing download folder: {download_path}")

            # Coordinate conversion
            lat_coord = translate_lat_to_geos5_native(lat)
            lon_coord = translate_lon_to_geos5_native(lon)
            lat_closest = find_closest_coordinate(lat_coord, lat_coords)
            lon_closest = find_closest_coordinate(lon_coord, lon_coords)

            # URL generation
            requested_lat = f'[{lat_closest}:1:{lat_closest}]'
            requested_lon = f'[{lon_closest}:1:{lon_closest}]'
            parameter = generate_url_params([name], '[0:1:23]', requested_lat, requested_lon)
            generated_URL = generate_download_links(years, database_url, database_id, parameter)

            # Download
            download_manager = DownloadManager()
            download_manager.set_username_and_password(username, password)
            download_manager.download_path = download_path
            download_manager.download_urls = generated_URL

            print('Saving to:', os.path.abspath(download_manager.download_path))
            print('Current working directory:', os.getcwd())

            download_manager.start_download(NUMBER_OF_CONNECTIONS)
        
            validate(name, download_manager)
            
             
        

    print('FINISHED')
    time.sleep(0.5)

    