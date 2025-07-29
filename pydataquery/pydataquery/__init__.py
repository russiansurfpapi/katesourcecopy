from __future__ import annotations

import itertools
import json
import logging
import re
import sys
import threading
import time
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Literal, get_args, overload
from urllib.parse import quote, urlencode

import numpy as np
import pandas as pd
import requests
from dateutil.relativedelta import relativedelta
from pydantic import BaseModel, Field, SecretStr, field_validator
from pytz import timezone
from tabulate import tabulate

__author__ = 'DataQuery by J.P. Morgan'
__email__ = 'DataQuery_PyDataQuery@jpmorgan.com'
__version__ = '1.0.0b7'
__updated__ = '2025-05-08'
__url__ = 'https://developer.jpmorgan.com/products/dataquery_api/guides/python-guide'
__all__ = ['DataQuery']

JOB_REF_DATA_DEFAULT = Literal[
    'expression',
    'date',
    'label',
    'message',
    'group_id',
    'group_name',
    'attribute_id',
    'attribute_name',
    'cusip',
    'isin',
    'instrument_name',
]
""" Allowed enumerations for the default job"""

JOB_REF_DATA_FXECNVOL = Literal['currency_pair', 'attribute', 'date', 'expression']
""" Allowed enumerations for FX the ECN Volumes job"""

DATAQUERY_CALENDAR = Literal[
    'CAL_WEEKDAYS',
    'CAL_ALLDAYS',
    'CAL_USBANK',
    'CAL_AUSTRALIA',
    'CAL_BELGIUM',
    'CAL_CANADA',
    'CAL_DENMARK',
    'CAL_EURO',
    'CAL_FINLAND',
    'CAL_FRANCE',
    'CAL_GERMANY',
    'CAL_HONGKONG',
    'CAL_IRELAND',
    'CAL_ITALY',
    'CAL_JAPAN',
    'CAL_MALAYSIA',
    'CAL_NETHERLANDS',
    'CAL_NEWZEALAND',
    'CAL_NYSE',
    'CAL_PORTUGAL',
    'CAL_SAFRICA',
    'CAL_SINGAPORE',
    'CAL_SPAIN',
    'CAL_SWEDEN',
    'CAL_SWITZERLAND',
    'CAL_USEXCH',
    'CAL_UK',
    'CALSOF',
    'CALTGT',
    'CALLIF',
    'CAL_EUR_UKFIN',
    'CAL_UK_TGT',
]
"""Allowed enumerations for DataQuery request calendar conventions

| Enum               | Description                |
| ------------------ | -------------------------- |
| **`CAL_WEEKDAYS`** | **All Weekdays (Default)** |
| `CAL_ALLDAYS`      | All Days                   |
| `CAL_AUSTRALIA`    | Australia                  |
| `CAL_BELGIUM`      | Belgium                    |
| `CAL_CANADA`       | Canada                     |
| `CAL_DENMARK`      | Denmark                    |
| `CAL_EURO`         | Euro                       |
| `CAL_EUR_UKFIN`    | TGT+UK Fin                 |
| `CAL_FINLAND`      | Finland                    |
| `CAL_FRANCE`       | France                     |
| `CAL_GERMANY`      | Germany                    |
| `CAL_HONGKONG`     | Hong Kong                  |
| `CAL_IRELAND`      | Ireland                    |
| `CAL_ITALY`        | Italy                      |
| `CAL_JAPAN`        | Japan                      |
| `CAL_MALAYSIA`     | Malaysia                   |
| `CAL_NETHERLANDS`  | Netherlands                |
| `CAL_NEWZEALAND`   | New Zealand                |
| `CAL_NYSE`         | NYSE                       |
| `CAL_PORTUGAL`     | Portugal                   |
| `CAL_SAFRICA`      | South Africa               |
| `CAL_SINGAPORE`    | Singapore                  |
| `CAL_SPAIN`        | Spain                      |
| `CAL_SWEDEN`       | Sweden                     |
| `CAL_SWITZERLAND`  | Switzerland                |
| `CAL_USEXCH`       | USEXCH                     |
| `CAL_UK`           | UK                         |
| `CAL_UK_TGT`       | TGT+UK                     |
| `CAL_USBANK`       | U.S. Bank                  |
| `CALLIF`           | Liffe UK Fin               |
| `CALSOF`           | Eurex DE FI                |
| `CALTGT`           | TARGET                     |
"""

DATAQUERY_FREQUENCY = Literal['FREQ_DAY', 'FREQ_INTRA', 'FREQ_WEEK', 'FREQ_MONTH', 'FREQ_QUARTER', 'FREQ_ANN']
"""Allowed enumerations for DataQuery request frequency conventions

| Enum           | Description         |
| -------------- | ------------------- |
| **`FREQ_DAY`** | **Daily (Default)** |
| `FREQ_WEEK`    | Weekly              |
| `FREQ_MONTH`   | Monthly             |
| `FREQ_QUARTER` | Quarterly           |
| `FREQ_ANN`     | Annually            |
| `FREQ_INTRA`   | Intra-day           |
"""

DATAQUERY_CONVERSION = Literal[
    'CONV_LASTBUS_ABS',
    'CONV_FIRSTBUS_ABS',
    'CONV_LASTBUS_REL',
    'CONV_FIRSTBUS_REL',
    'CONV_SUM_ABS_SDT',
    'CONV_SUM_ABS_EDT',
    'CONV_SUM_REL_SDT',
    'CONV_SUM_REL_EDT',
    'CONV_AVG_ABS_SDT',
    'CONV_AVG_ABS_EDT',
    'CONV_AVG_REL_SDT',
    'CONV_AVG_REL_EDT',
]
"""Allowed enumerations for DataQuery request data conversion conventions

| Enum                   | Description                                        |
| ---------------------- | -------------------------------------------------- |
| **`CONV_LASTBUS_ABS`** | **Last Business Day of Absolute Period (Default)** |
| `CONV_FIRSTBUS_ABS`    | First Business Day of Absolute Period              |
| `CONV_LASTBUS_REL`     | Last Business Day of Relative Period               |
| `CONV_FIRSTBUS_REL`    | First Business Day of Relative Period              |
| `CONV_SUM_ABS_SDT`     | Sum of Absolute Period (Start Date)                |
| `CONV_SUM_ABS_EDT`     | Sum of Absolute Period (End Date)                  |
| `CONV_SUM_REL_SDT`     | Sum of Relative Period (Start Date)                |
| `CONV_SUM_REL_EDT`     | Sum of Relative Period (End Date)                  |
| `CONV_AVG_ABS_SDT`     | Average of Absolute Period (Start Date)            |
| `CONV_AVG_ABS_EDT`     | Average of Absolute Period (End Date)              |
| `CONV_AVG_REL_SDT`     | Average of Relative Period (Start Date)            |
| `CONV_AVG_REL_EDT`     | Average of Relative Period (End Date)              |
"""

DATAQUERY_NAN_TREATMENT = Literal[
    'NA_NOTHING',
    'NA_LAST',
    'NA_NEXT',
    'NA_INTERP',
]
"""Allowed enumerations for DataQuery request NA data treatment conventions

| Enum             | Description                |
| ---------------- | -------------------------- |
| **`NA_NOTHING`** | **Leave as N/A (Default)** |
| `NA_LAST`        | Last valid value           |
| `NA_NEXT`        | Next valid value           |
| `NA_INTERP`      | Interpolated value         |
"""

DATAQUERY_DATA = Literal['ALL', 'NO_REFERENCE_DATA', 'REFERENCE_ONLY']
"""Allowed enumerations for DataQuery request frequency conventions

| Enum                | Description                                         |
| ------------------- | --------------------------------------------------- |
| **`ALL`**           | **Return both reference data and values (Default)** |
| `REFERENCE_DATA`    | Return reference data only                          |
| `NO_REFERENCE_DATA` | Return values only                                  |
"""

FXECNVOL_CCYS_DEFAULT = Literal[
    'AUDJPY',
    'AUDNZD',
    'AUDUSD',
    'EURCHF',
    'EURCZK',
    'EURDKK',
    'EURGBP',
    'EURHUF',
    'EURJPY',
    'EURNOK',
    'EURPLN',
    'EURRON',
    'EURSEK',
    'EURUSD',
    'GBPUSD',
    'NOKSEK',
    'NZDUSD',
    'USDCAD',
    'USDCHF',
    'USDCNH',
    'USDCZK',
    'USDDKK',
    'USDHKD',
    'USDHUF',
    'USDILS',
    'USDJPY',
    'USDMXN',
    'USDNOK',
    'USDPLN',
    'USDRUB',
    'USDSEK',
    'USDSGD',
    'USDTHB',
    'USDTRY',
    'USDZAR',
    'ASIA',
    'CEMEA',
    'COMMODITY',
    'EM',
    'G10',
    'LATAM',
    'MAJOR',
    'PETRO',
    'RESERVE',
]
"""Allowed enumerations for FX ECN Volumes currencies"""

FXECNVOL_CCYS_NDF = Literal['USDBRL', 'USDINR', 'USDKRW']
"""Allowed enumerations for FX ECN Volumes non-deliverable forward currencies"""

FXECNVOL_ATTRIBUTES = Literal['ECNVOL', 'AVGSPRDHIST', 'ECNVOLHIST', 'ANNVOLHIST', 'AVGSPRD', 'ANNVOL']
"""Allowed enumerations for FX ECN Volumes attributes"""

OAUTH_SERVER = 'https://authe.jpmorgan.com/as/token.oauth2'
DATAQUERY_SERVER = 'https://api-developer.jpmorgan.com/research/dataquery-authe/api/v2'


if __name__ == '__main__':
    print(f'{__author__} | {__email__}')
    print(f'Version: {__version__} | Updated on: {__updated__}')
    print(f'For more information, please visit {__url__}')


logger = logging.getLogger(__name__)
logger.setLevel(level=10)


class DQLoggingFormatter(logging.Formatter):
    def __init__(
        self,
        fmt='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S.%f%z %Z',
        style='%',
        to_timezone: str = 'UTC',
    ):
        super().__init__(fmt, datefmt, style)
        self.to_timezone: str = to_timezone or 'UTC'

    def formatTime(self, record, datefmt: str = None) -> str:
        return datetime.fromtimestamp(record.created, tz=timezone(self.to_timezone)).strftime(datefmt or self.datefmt)


def rate_limit(interval):
    """Decorator to limit the rate of API calls using the token bucket algorithm.

    Args:
        limit (int): Maximum number of calls allowed within the interval.
        interval (float): Time window (in seconds) during which the limit applies.

    Returns:
        function: Decorated function.
    """

    def decorator(func):
        last_called = 0
        lock = threading.RLock()

        @wraps(func)
        def wrapper(*args, **kwargs):
            nonlocal last_called

            # Acquire the lock to ensure thread safety
            with lock:
                current_time = time.time()
                time_elapsed = current_time - last_called
                last_called = current_time

                if time_elapsed * 1000 > interval:
                    return func(*args, **kwargs)

                # Calculate sleep time until a token becomes available
                sleep_time = interval / 1000 - time_elapsed
                logger.info(
                    f'Rate limited at one API request per {interval:,.0f} milliseconds. Will resume in {sleep_time * 1000:,.2f} milliseconds.'
                )
                time.sleep(sleep_time)
                # Retry the function call after sleeping
                return wrapper(*args, **kwargs)

        return wrapper

    return decorator


def pivot_aggfunc(values, aggfunc: str = 'mean'):
    """Customized wrapper for pivot table aggregation function"""
    try:
        # Convert numeric values to floats
        floats = [float(x) for x in values if isinstance(x, (int, float))]
        if floats and hasattr(np, aggfunc):
            # Calculate the aggregation function if any floats are found
            pd_agg_func = getattr(np, aggfunc)
            return pd_agg_func(floats)
        else:
            # Return numeric value directly if it's numeric, otherwise return a list of non-numeric values
            if hasattr(values, '__iter__'):
                if non_numeric_values := set([x for x in values if not isinstance(x, (int, float))]):
                    if len(non_numeric_values) > 1:
                        return list(non_numeric_values)
                    else:
                        return list(non_numeric_values)[0]
            return values  # If all values are numeric or if the input is not a list
    except ValueError:
        # If conversion to float fails, return non-numeric values
        return values


def raise_error(
    error_message: str,
    log_level: int = logging.CRITICAL,
    error_type: type = ValueError,
    raise_message: Exception | None = None,
) -> None:
    """Log an error message and raise an error of a specified type.

    Args:
        error_message (str): The error message to be logged.
        log_level (int): The logging level for the error message.
        error_type (type): The type of error to be raised.
        raise_message (str, optional): An optional message to be raised as the error message.

    Returns:
        None
    """
    logger.log(log_level, error_message)
    if raise_message:
        logger.log(log_level, raise_message)
        raise error_type(error_message) from raise_message
    else:
        raise error_type(error_message)


@overload
def convert_relative_date(
    date_str: str,
    return_as: Literal['datetime'] = ...,
    *,
    to_timezone: str = ...,
    key_name: str = ...,
) -> datetime: ...


@overload
def convert_relative_date(
    date_str: str,
    return_as: Literal['str_format'],
    *,
    str_format: str = ...,
    to_timezone: str = ...,
    key_name: str = ...,
) -> str: ...


@overload
def convert_relative_date(
    date_str: str,
    return_as: Literal['as_is'],
) -> str: ...


def convert_relative_date(
    date_str: str,
    return_as: Literal['as_is', 'str_format', 'datetime'] = 'datetime',
    *,
    str_format: str = '%Y%m%d',
    to_timezone: str = 'UTC',
    key_name: str = 'date_str',
) -> str | datetime:
    """Converts a relative date string to an absolute date object.

    Args:
        date_str (str): The relative date string to be converted.
        return_as (Literal['as_is', 'str_format', 'datetime'], optional): The format to return the date in. Defaults to 'datetime'.
        str_format (str, optional): The format string to use if returning the date as a string.
        to_timezone (str, optional): The timezone to use for conversion. Defaults to 'UTC'.
        key_name (str, optional): The key name associated with the date string.

    Returns:
        str: If return_as='str_format', The converted absolute date based on the input parameters.
        datetime: If return_as='datetime', The converted absolute date based on the input parameters.
    """
    date_str = date_str.upper()

    now = datetime.now(timezone(to_timezone or 'UTC'))

    if date_str == 'NOW':
        absolute_date = now
    elif date_str == 'CURRENT_DAY':
        absolute_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif date_str == 'TODAY':
        absolute_date = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    else:
        match = re.fullmatch(
            r'(?i)(?P<day>TODAY|CURRENT_DAY|NOW)?(?P<operator>[+-]?)\s*(?P<value>\d+)\s*(?P<unit>H|D|W|M|Y|BD)',
            date_str,
        )
        if not match:
            raise_error(
                f'Invalid relative date format. It should be `TODAY-nX` '
                f"where `n` is an integer and `X` is one of ['H', 'D', 'BD', 'W', 'M', 'Y']. "
                f'{key_name}={date_str}',
            )

        relative_values = match.groupdict()
        value = int(relative_values['value'])

        delta = {
            'H': timedelta(hours=value),
            'D': timedelta(days=value),
            'W': timedelta(weeks=value),
            'M': relativedelta(months=value),
            'Y': relativedelta(years=value),
            'BD': pd.offsets.BusinessDay(n=value),
        }[relative_values['unit']]

        absolute_date = (
            now - timedelta(days=date_str.count('TODAY')) + (delta if relative_values['operator'] == '+' else -delta)
        )

    if return_as == 'as_is':
        return date_str
    if return_as == 'datetime':
        return absolute_date
    if return_as == 'str_format':
        return absolute_date.strftime(str_format or '%Y%m%d')


@overload
def get_absolute_date(
    date_value: str | datetime | pd.Timestamp,
    return_as: Literal['datetime'] = ...,
    *,
    str_format: str = ...,
    to_timezone: str = ...,
) -> datetime: ...


@overload
def get_absolute_date(
    date_value: str | datetime | pd.Timestamp,
    return_as: Literal['str_format'],
    *,
    str_format: str = ...,
    to_timezone: str = ...,
) -> str: ...


@overload
def get_absolute_date(
    date_value: datetime | pd.Timestamp,
    return_as: Literal['as_is'],
) -> datetime: ...


@overload
def get_absolute_date(
    date_value: str,
    return_as: Literal['as_is'],
) -> str: ...


def get_absolute_date(
    date_value: str | datetime | pd.Timestamp,
    return_as: Literal['as_is', 'str_format', 'datetime'] = 'datetime',
    *,
    str_format: str = '%Y%m%d',
    to_timezone: str = 'UTC',
) -> str | datetime:
    """A function to get the absolute date value based on different input types and return formats.

    Args:
        date_value (str | datetime | pd.Timestamp): The input date value that can be a string, datetime, or pd.Timestamp.
        return_as (Literal['as_is', 'str_format', 'datetime'], optional): The format in which the date should be returned. Defaults to 'datetime'.
        str_format (str, optional): The format string for the output date if return_as is 'str_format'.
        to_timezone (str, optional): The timezone to convert the date to.

    Returns:
        str | datetime: The absolute date value based on the input and return format.
    """
    to_timezone_tz = timezone(to_timezone or 'UTC')

    if isinstance(date_value, (datetime, pd.Timestamp)):
        final_datetime = (
            date_value.astimezone(to_timezone_tz) if date_value.tzinfo else to_timezone_tz.localize(date_value)
        )
    elif isinstance(date_value, str):
        date_value = date_value.upper()
        final_datetime = (
            convert_relative_date(date_value, to_timezone=to_timezone)
            if any(x in date_value for x in ['TODAY', 'CURRENT_DAY', 'NOW'])
            else pd.Timestamp(date_value, tzinfo=to_timezone_tz).to_pydatetime()
        )
    else:
        raise_error(
            f'The date value must be a string, a datetime or pd.Timestamp. Current date_value={date_value!r}',
            error_type=TypeError,
        )

    if return_as == 'as_is':
        return date_value
    elif return_as == 'datetime':
        return final_datetime
    else:
        return final_datetime.strftime(str_format or '%Y%m%d')


@overload
def _validate_literals(
    input_value: str,
    input_name: str,
    allowed_values: list[str | None] | tuple[Any],
) -> str: ...


@overload
def _validate_literals(
    input_value: list[str],
    input_name: str,
    allowed_values: list[str | None] | tuple[Any],
) -> list[str]: ...


@overload
def _validate_literals(
    input_value: None,
    input_name: str,
    allowed_values: list[str | None] | tuple[Any],
) -> None: ...


def _validate_literals(
    input_value: str | list[str] | None,
    input_name: str,
    allowed_values: list[str | None] | tuple[Any],
) -> str | list[str] | None:
    """Validate the input value against a list of allowed values and return the input value if it is valid"""
    if input_value is None:
        return input_value

    if isinstance(input_value, str) and input_value not in allowed_values:
        error_message = f'`{input_name}` should be one of {allowed_values}. [input_value={input_value!r}, input_type={type(input_value).__name__!r}]'
        raise_error(error_message, logging.CRITICAL, KeyError)
    elif isinstance(input_value, list) and not all(item in allowed_values for item in input_value):
        error_message = f'`{input_name}` should only have elements from {allowed_values}. [input_values={input_value!r}, input_type={type(input_value).__name__!r}, unsupported_values={list(set(input_value) - set(allowed_values))}]'
        raise_error(error_message, logging.CRITICAL, KeyError)

    return input_value


@overload
def dedupe_expressions(
    expressions: str | list[str] | pd.Series[str],
    include_len: Literal[False] | None = ...,
) -> pd.Series[str]: ...


@overload
def dedupe_expressions(
    expressions: str | list[str] | pd.Series[str],
    include_len: Literal[True],
) -> tuple[pd.Series[str], int, int]: ...


def dedupe_expressions(
    expressions: str | list[str] | pd.Series[str],
    include_len: bool | None = False,
) -> pd.Series[str] | tuple[pd.Series[str], int, int]:
    """Deduplicate a series of expressions.

    Args:
        expressions (str | list[str] | pd.Series[str]): The input expressions to deduplicate.
        include_len (bool | None, optional): Whether to include the length of expressions in the return tuple. Defaults to False.

    Returns:
        pd.Series[str] | tuple[pd.Series[str], int, int]: Either a deduplicated series of expressions or a tuple containing the deduplicated series, the original length, and the deduplicated length.

    This function takes in a series of expressions and removes any duplicates. It can return either a deduplicated series of expressions or a tuple containing the deduplicated series, the original length, and the deduplicated length.
    """
    # Convert `expressions` to a pandas Series if it is not already.
    expressions = expressions if isinstance(expressions, pd.Series) else pd.Series(expressions)

    # Get the lengths of the original expressions and the deduplicated expressions.
    len_expr = len(expressions)
    unique_expr = expressions.drop_duplicates()
    len_unique_expr = len(unique_expr)

    # If there were duplicated expressions, log a message.
    if len_expr != len_unique_expr:
        logger.info(
            f'{len_expr - len_unique_expr} duplicated expression(s) found in `expressions` and removed. Now expressions_len={len_unique_expr:,}.'
        )

    # Return either a deduplicated series of expressions or a tuple containing the deduplicated series, the original length, and the deduplicated length.
    return (unique_expr, len_expr, len_unique_expr) if include_len else unique_expr


class DataQuery(BaseModel, validate_assignment=True, arbitrary_types_allowed=True):
    """DataQuery class to interact with DataQuery by J.P. Morgan API

    Example:
        ```py
        # Import PyDataQuery
        from pydataquery import DataQuery

        # Create a client
        dq = DataQuery(
            client_id='YOUR_CLIENT_ID',
            client_secret='YOUR_CLIENT_SECRET',
            # https_proxy='YOUR_PROXY',
            preferred_timezone='UTC',
        )

        # Create a job of expressions
        job = dq.create_job(
            expressions=[
                'DB(CFX,EUR,)',
                'DB(CDS,TRAC-X,NAMERI125UNF05ONRUN_000_003,JPM_RISKYDUR_CM_MID)',
                'DB(CBN,DEM,10,MIDYLD)',
                'DB(MBSDB,DAILYIDX,FI_SWP_03_CARRY_2M)',
                'DB(FGB,S,20370815,912833Z52,REPO_03W)',
                'DB(CCV,CRVSWAPMMKT,EUR,20Y,,RT_MID)',
                'DB(MTE,frf/gov/pc//10Y/rate)',
                'DB(CDSCRV,220578,5Y,IMMRATE)',
                'DB(FXO,RR,USD,TRY,1M,25,VOL)',
            ]
        )

        # Execute the job
        job.execute()

        # Convert the job to a data frame
        df = job.to_dataframe()
        df

        # Or convert the job to a data frame of a pivot table
        df_pivot = job.to_pivot_table()


        # Export the data frame

        ### `pip install pyarrow` is required. Recommended for data post-processing and analysis in Python
        df.to_parquet('df_parquet.parquet')

        #### `pip install XlsxWriter` is required
        df.to_excel('df_excel.xlsx')

        #### Not recommended as its size can be large when reference data is large
        df.to_csv('df_csv.csv')
        ```

    Attributes:
        client_id (str): Your Client ID for DataQuery API (required)
        client_secret (str): Your Client Secret for DataQuery API (required)
        https_proxy (str, optional): Proxy to access a secure web server. Please consult your Technology team for the setting if required. Default to None.
        log_level (int, optional): The level of logging. The lower the number, the detailed logging would be. Defaults to 20.
        log_path (str, optional): The file path for logging output. Defaults to './dataquery_api.log'.
        rate_limit (int, optional): The rate limit per API requests in milliseconds. Defaults to 350.
        expressions_per_request (int, optional): The count of expressions to be grouped for each DataQuery API request. Must be between 1 to 20 expressions (inclusive). Defaults to 20.
        preferred_timezone (str, optional): The preferred timezone when timezone conversion is applicable. Currently impacting 1) intra-day job for `TimeSeriesExpressionJob.to_dataframe()` and `TimeSeriesExpressionJob.to_pivot_table()` and 2) logging timestamp. Please refer to https://en.wikipedia.org/wiki/List_of_tz_database_time_zones for the full list of time zone values. Defaults to 'UTC'.
        start_date (str, optional): `start-date` for DataQuery API request: the start date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to 'TODAY-5D'.
        end_date (str, optional): `end-date` for DataQuery API request: the end date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to 'TODAY'.
        calendar (DATAQUERY_CALENDAR, optional): `calendar` for DataQuery API request: time series will return data according to the calendar's working days. Allowed enumerations: ['CAL_WEEKDAYS', 'CAL_ALLDAYS', 'CAL_USBANK', 'CAL_AUSTRALIA', 'CAL_BELGIUM', 'CAL_CANADA', 'CAL_DENMARK', 'CAL_EURO', 'CAL_FINLAND', 'CAL_FRANCE', 'CAL_GERMANY', 'CAL_HONGKONG', 'CAL_IRELAND', 'CAL_ITALY', 'CAL_JAPAN', 'CAL_MALAYSIA', 'CAL_NETHERLANDS', 'CAL_NEWZEALAND', 'CAL_NYSE', 'CAL_PORTUGAL', 'CAL_SAFRICA', 'CAL_SINGAPORE', 'CAL_SPAIN', 'CAL_SWEDEN', 'CAL_SWITZERLAND', 'CAL_USEXCH', 'CAL_UK', 'CALSOF', 'CALTGT', 'CALLIF', 'CAL_EUR_UKFIN', 'CAL_UK_TGT']. Defaults to 'CAL_WEEKDAYS'.
        frequency (DATAQUERY_FREQUENCY, optional): `frequency` for DataQuery API request: the frequency of time series data. Allowed enumerations: ['FREQ_DAY', 'FREQ_INTRA', 'FREQ_WEEK', 'FREQ_MONTH', 'FREQ_QUARTER', 'FREQ_ANN']. Defaults to 'FREQ_DAY'.
        conversion (DATAQUERY_CONVERSION, optional): `conversion` for DataQuery API request: the time series data frequency conversion. Allowed enumerations: ['CONV_LASTBUS_ABS', 'CONV_FIRSTBUS_ABS', 'CONV_LASTBUS_REL', 'CONV_FIRSTBUS_REL', 'CONV_SUM_ABS_SDT', 'CONV_SUM_ABS_EDT', 'CONV_SUM_REL_SDT', 'CONV_SUM_REL_EDT', 'CONV_AVG_ABS_SDT', 'CONV_AVG_ABS_EDT', 'CONV_AVG_REL_SDT', 'CONV_AVG_REL_EDT']. Defaults to 'CONV_LASTBUS_ABS'.
        nan_treatment (DATAQUERY_NAN_TREATMENT, optional): `nan_treatment` for DataQuery API request: missing data point convention for time-series. Time series can have missing data points due to holidays and other factors. Allowed enumerations: ['NA_NOTHING', 'NA_LAST', 'NA_NEXT', 'NA_INTERP']. Defaults to 'NA_NOTHING'.
        data (DATAQUERY_DATA, optional): `data` for DataQuery API request: specify if both reference and time series data (ALL), time series data only (NO_REFERENCE_DATA) or reference data only (REFERENCE_ONLY) should be returned. Allowed enumerations: ['ALL', 'NO_REFERENCE_DATA', 'REFERENCE_ONLY']. Defaults to 'ALL'.
    """

    client_id: str = Field(description='Your Client ID for DataQuery API (required)')
    """Your Client ID for DataQuery API (required)"""
    client_secret: SecretStr = Field(description='Your Client Secret for DataQuery API (required)')
    """Your Client Secret for DataQuery API (required)"""
    https_proxy: str | None = Field(default=None)
    """Proxy to access a secure web server. Please consult your Technology team for the setting if required. Default to None."""
    log_level: int = Field(default=logging.INFO)
    """The level of logging. The lower the number, the detailed logging would be. Defaults to 20."""
    log_path: str = Field(default='./dataquery_api.log')
    """The file path for logging output. Defaults to './dataquery_api.log'."""
    rate_limit: int = Field(default=350, ge=250)
    """The rate limit per API requests in milliseconds. Defaults to 350."""
    expressions_per_request: int = Field(default=20, ge=1, le=20)
    """The count of expressions to be grouped for each DataQuery API request. Must be between 1 to 20 expressions (inclusive). Defaults to 20."""
    start_date: str = Field(default='TODAY-5D')
    """`start-date` for DataQuery API request: the start date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to 'TODAY-5D'."""
    end_date: str = Field(default='TODAY')
    """`end-date` for DataQuery API request: the end date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to 'TODAY'."""
    calendar: DATAQUERY_CALENDAR = Field(default='CAL_WEEKDAYS')
    """`calendar` for DataQuery API request: time series will return data according to the calendar's working days. Allowed enumerations: ['CAL_WEEKDAYS', 'CAL_ALLDAYS', 'CAL_USBANK', 'CAL_AUSTRALIA', 'CAL_BELGIUM', 'CAL_CANADA', 'CAL_DENMARK', 'CAL_EURO', 'CAL_FINLAND', 'CAL_FRANCE', 'CAL_GERMANY', 'CAL_HONGKONG', 'CAL_IRELAND', 'CAL_ITALY', 'CAL_JAPAN', 'CAL_MALAYSIA', 'CAL_NETHERLANDS', 'CAL_NEWZEALAND', 'CAL_NYSE', 'CAL_PORTUGAL', 'CAL_SAFRICA', 'CAL_SINGAPORE', 'CAL_SPAIN', 'CAL_SWEDEN', 'CAL_SWITZERLAND', 'CAL_USEXCH', 'CAL_UK', 'CALSOF', 'CALTGT', 'CALLIF', 'CAL_EUR_UKFIN', 'CAL_UK_TGT']. Defaults to 'CAL_WEEKDAYS'."""
    frequency: DATAQUERY_FREQUENCY = Field(default='FREQ_DAY')
    """`frequency` for DataQuery API request: the frequency of time series data. Allowed enumerations: ['FREQ_DAY', 'FREQ_INTRA', 'FREQ_WEEK', 'FREQ_MONTH', 'FREQ_QUARTER', 'FREQ_ANN']. Defaults to 'FREQ_DAY'."""
    conversion: DATAQUERY_CONVERSION = Field(default='CONV_LASTBUS_ABS')
    """`conversion` for DataQuery API request: the time series data frequency conversion. Allowed enumerations: ['CONV_LASTBUS_ABS', 'CONV_FIRSTBUS_ABS', 'CONV_LASTBUS_REL', 'CONV_FIRSTBUS_REL', 'CONV_SUM_ABS_SDT', 'CONV_SUM_ABS_EDT', 'CONV_SUM_REL_SDT', 'CONV_SUM_REL_EDT', 'CONV_AVG_ABS_SDT', 'CONV_AVG_ABS_EDT', 'CONV_AVG_REL_SDT', 'CONV_AVG_REL_EDT']. Defaults to 'CONV_LASTBUS_ABS'."""
    nan_treatment: DATAQUERY_NAN_TREATMENT = Field(default='NA_NOTHING')
    """`nan_treatment` for DataQuery API request: missing data point convention for time-series. Time series can have missing data points due to holidays and other factors. Allowed enumerations: ['NA_NOTHING', 'NA_LAST', 'NA_NEXT', 'NA_INTERP']. Defaults to 'NA_NOTHING'."""
    data: DATAQUERY_DATA = Field(default='ALL')
    """`data` for DataQuery API request: specify if both reference and time series data (ALL), time series data only (NO_REFERENCE_DATA) or reference data only (REFERENCE_ONLY) should be returned. Allowed enumerations: ['ALL', 'NO_REFERENCE_DATA', 'REFERENCE_ONLY']. Defaults to 'ALL'."""
    preferred_timezone: str = Field(default='UTC')
    """The preferred timezone when timezone conversion is applicable. Currently impacting 1) intra-day job for `TimeSeriesExpressionJob.to_dataframe()` and `TimeSeriesExpressionJob.to_pivot_table()` and 2) logging timestamp. Please refer to https://en.wikipedia.org/wiki/List_of_tz_database_time_zones for the full list of time zone values. Defaults to 'UTC'."""
    verify_tls_certificate: bool | str = Field(default=True)
    """Either a boolean, in which case it controls whether we verify the server's TLS certificate, or a string, in which case it must be a path to a CA bundle to use. Not recommended to set as False for security reasons. For more details, please consult with your IT Security department. Defaults to True."""

    oauth_expires_at: datetime = Field(default=None)
    oauth_access_token: SecretStr = Field(default=None)
    user_agent: str = Field(
        default=f'Python-{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}/requests-{requests.__version__}/DataQuery-{__version__}',
        frozen=True,
    )

    def __dir__(self):
        return [
            'create_job',
            'create_fxecnvol_job',
            'get_oauth_access_token',
            'list_methods',
            'test_connection',
        ]

    def model_post_init(self, *args, **kwargs):
        # Set up logging

        while logger.handlers:
            handler = logger.handlers[0]
            logger.removeHandler(handler)
            handler.close()

        logging_formatter = DQLoggingFormatter(to_timezone=self.preferred_timezone)

        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(logging_formatter)
        console_handler.setLevel(self.log_level)
        console_handler.name = 'console_handler'
        logger.addHandler(console_handler)

        if self.log_path:
            file_handler = logging.FileHandler(filename=self.log_path)
            file_handler.setFormatter(logging_formatter)
            file_handler.setLevel(10)  # File always output at debug level
            file_handler.name = 'file_handler'
            logger.addHandler(file_handler)

        logger.info(f'DataQuery initialized with client_id={self.client_id!r}')

        # preferred_timezone
        logger.info(
            f"Set preferred_timezone={self.preferred_timezone!r}. current_time='{get_absolute_date('NOW', to_timezone=self.preferred_timezone):%Y-%m-%d %H:%M:%S.%f%z %Z}'"
        )

    def __repr__(self):
        # Replace default class representation with key attribute and values as info
        exclude_list = ['oauth_access_token', 'chained']
        return '\n'.join(
            [
                'DataQuery attributes:',
                tabulate(
                    ([k, v] for k, v in self.__dict__.items() if k not in exclude_list),
                    headers=['key', 'value'],
                    disable_numparse=True,
                    tablefmt='pretty',
                    colalign=('left', 'left'),
                ),
                '\n',
                self.list_methods(return_str=True),
                '\n',
                'Useful information:',
                tabulate(
                    [
                        ['Support', __email__],
                        ['API Specifications', __url__],
                        ['DataQuery Web UI', 'https://markets.jpmorgan.com/#dataquery'],
                    ],
                    disable_numparse=True,
                    tablefmt='pretty',
                    colalign=('left', 'left'),
                ),
            ],
        )

    @overload
    def list_methods(self, return_str: Literal[False]) -> None: ...

    @overload
    def list_methods(self, return_str: Literal[True]) -> str: ...

    def list_methods(self, return_str: bool = False) -> str | None:
        """Object representation to list all available methods."""
        method_table = '\n'.join(
            [
                'Available methods:',
                tabulate(
                    [[v] for v in dir(self)],
                    showindex='always',
                    tablefmt='pretty',
                    stralign='left',
                ),
            ]
        )
        if return_str:
            return method_table
        else:
            print(method_table)

    @field_validator('preferred_timezone')
    def _validate_preferred_timezone(cls, v: str, field) -> str:
        if field.data.get('user_agent'):
            logging_formatter = DQLoggingFormatter(to_timezone=v)
            for index, handler in enumerate(logger.handlers):
                logger.handlers[index].setFormatter(logging_formatter)
            logger.info(
                f"Set preferred_timezone={v!r}. current_time='{get_absolute_date('NOW', to_timezone=v):%Y-%m-%d %H:%M:%S.%f%z %Z}'"
            )
        return v

    @field_validator(
        'start_date',
        'end_date',
    )
    def _validate_date(cls, v: str, field) -> str:
        """Validate and process the start and end dates for a DataQuery object.

        Args:
            v (str): The date string to be validated and processed.
            field (Field): The field object that represents the start or end date.

        Returns:
            str: The validated and processed date value.
        """
        v = get_absolute_date(v, return_as='as_is')

        if field.field_name == 'start_date':
            sd = v
            ed = field.data.get('end_date')
        else:
            sd = field.data.get('start_date')
            ed = v

        if sd is not None and ed is not None:
            days_between = (get_absolute_date(ed) - get_absolute_date(sd)).days

            if days_between > 751:
                logger.info(f'DataQuery default attribute `{field.field_name}` set to {v!r}')
                logger.warning(
                    f'Potential long process time due to date range exceeding two years: {days_between / 365:.01f} years.'
                )
            elif days_between < 0:
                error_message = f'end_date={ed!r} is {-days_between:,} day(s) beyond start_date{sd!r}. Please set the correct date. Or set the start date first.'
                logger.critical(error_message)
                raise ValueError(error_message)
            else:
                logger.info(
                    f'DataQuery default attribute `{field.field_name}` set to {v!r}. Date range: {days_between} day(s).'
                )

        logger.info(
            f'DataQuery default attribute `{field.field_name}` set to {v!r} (client_id={field.data["client_id"]!r})'
        )

        return v

    @field_validator('log_level')
    @classmethod
    def _update_log_level(cls, v, field):
        # Update log level
        if field.data.get('user_agent'):
            for index, handler in enumerate(logger.handlers):
                if handler.name == 'console_handler':
                    logger.handlers[index].setLevel(level=v)
                    logger.info(f"Set console `log_level` to '{v}'")
        return v

    @field_validator('log_path')
    def _update_log_path(cls, v, field):
        # Update log path
        if field.data.get('user_agent'):
            if len(logger.handlers) > 1:
                handler = logger.handlers[1]
                logger.removeHandler(handler)
                handler.close()
            file_handler = logging.FileHandler(filename=v)
            file_handler.setFormatter(DQLoggingFormatter(to_timezone=field.data['preferred_timezone']))
            file_handler.name = 'file_handler'
            file_handler.setLevel(level=10)
            logger.addHandler(file_handler)
            logger.info(f'Set `log_path` to {v!r} ({logger.handlers[1].baseFilename!r})')
        return v

    def create_job(self, expressions: str | list[str] | pd.Series[str]) -> TimeSeriesExpressionJob:
        """Create a DataQuery job with a list of expressions

        Args:
            expressions (str | list[str] | pd.Series[str]): The list of expressions for the job

        Returns:
            TimeSeriesExpressionJob: The job for the list of expressions
        """
        expressions = dedupe_expressions(expressions).dropna()
        df = TimeSeriesExpressionJob._expressions_to_job(expressions)
        logger.debug(f'Created a job of {len(df)} expression(s)')
        return TimeSeriesExpressionJob(df=df, dq_client=self)

    def create_fxecnvol_job(
        self,
        attributes: list[FXECNVOL_ATTRIBUTES] | FXECNVOL_ATTRIBUTES,
        ccys: list[FXECNVOL_CCYS_DEFAULT] | FXECNVOL_CCYS_DEFAULT,
        ndfccys: list[FXECNVOL_CCYS_NDF] | FXECNVOL_CCYS_NDF | None = None,
    ) -> TimeSeriesExpressionJob:
        """Generates a TimeSeriesExpressionJob based on the given attributes and currencies.

        Args:
            attributes (list[FXECNVOL_ATTRIBUTES] | FXECNVOL_ATTRIBUTES): List of FX ECN Volumes attributes for the job. Allowed enumerations: ['ECNVOL', 'AVGSPRDHIST', 'ECNVOLHIST', 'ANNVOLHIST', 'AVGSPRD', 'ANNVOL'].
            ccys (list[FXECNVOL_CCYS_DEFAULT] | FXECNVOL_CCYS_DEFAULT): List of FX ECN Volumes currencies for the job. Allowed enumerations: ['AUDJPY', 'AUDNZD', 'AUDUSD', 'EURCHF', 'EURCZK', 'EURDKK', 'EURGBP', 'EURHUF', 'EURJPY', 'EURNOK', 'EURPLN', 'EURRON', 'EURSEK', 'EURUSD', 'GBPUSD', 'NOKSEK', 'NZDUSD', 'USDCAD', 'USDCHF', 'USDCNH', 'USDCZK', 'USDDKK', 'USDHKD', 'USDHUF', 'USDILS', 'USDJPY', 'USDMXN', 'USDNOK', 'USDPLN', 'USDRUB', 'USDSEK', 'USDSGD', 'USDTHB', 'USDTRY', 'USDZAR', 'ASIA', 'CEMEA', 'COMMODITY', 'EM', 'G10', 'LATAM', 'MAJOR', 'PETRO', 'RESERVE'].
            ndfccys (list[FXECNVOL_CCYS_NDF] | FXECNVOL_CCYS_NDF | None, optional): List of non-deliverable forward currencies. Allowed enumerations: ['USDBRL', 'USDINR', 'USDKRW']. Defaults to None.

        Returns:
            TimeSeriesExpressionJob: The generated TimeSeriesExpressionJob.
        """
        attributes = _validate_literals(
            [attributes] if isinstance(attributes, str) else attributes,
            'attributes',
            get_args(FXECNVOL_ATTRIBUTES),
        )
        ccys = _validate_literals(
            [ccys] if isinstance(ccys, str) else ccys,
            'ccys',
            get_args(FXECNVOL_CCYS_DEFAULT),
        )
        if ndfccys:
            ndfccys = _validate_literals(
                [ndfccys] if isinstance(ndfccys, str) else ndfccys,
                'ndfccys',
                get_args(FXECNVOL_CCYS_NDF),
            )

        expressions = [f'DB(ECN,{ccy}..{attr})' for attr in attributes for ccy in ccys] + [
            f'DB(ECN,{ccy}..{attr if attr != "ECNVOL" else "ECNVOLNDF"})'
            for attr in attributes
            for ccy in ndfccys or []
        ]
        df = TimeSeriesExpressionJob._expressions_to_job(expressions)
        return TimeSeriesExpressionJob(df=df, dq_client=self, job_type='fxecnvol')

    def test_connection(self, urls: list[str] | None = None) -> None:
        """Test the connection to a list of URLs by sending HTTP GET requests and checking the response status code.

        Args:
            urls (List[str], optional): A list of URLs to test the connection. Defaults to ["https://google.com", "https://github.com/jpmorganchase", "https://jpmorgan.com"].

        Returns:
            None
        """
        urls = urls or [
            'https://google.com',
            'https://github.com/jpmorganchase',
            'https://jpmorgan.com',
        ]

        logger.info(f'Current proxy: https_proxy={self.https_proxy!r}')
        len_urls = len(urls)

        for i, url in enumerate(urls):
            logger.info(f'Testing {i + 1}/{len_urls}: {url}')
            try:
                res = requests.get(
                    url=url,
                    proxies={'https': self.https_proxy} if self.https_proxy else {},
                    verify=self.verify_tls_certificate,
                )
                if res.status_code == 200:
                    logger.info(
                        f'Successfully received status code {res.status_code} in {res.elapsed.total_seconds()} seconds'
                    )
            except requests.exceptions.ConnectionError as e:
                raise_error(
                    "Your environment is unable to access the secure web server over the Internet. Please consult your firm's Technology support guidance on HTTPS proxy setting.",
                    log_level=logging.CRITICAL,
                    error_type=requests.exceptions.ConnectionError,
                    raise_message=e,
                )

        logger.info('Test completed successfully!')

    @overload
    def get_api(
        self,
        url: str,
        return_status_code: Literal[True],
        error_handling: Literal['raise', 'ignore'] = 'raise',
        additional_headers: dict[str, str] = ...,
    ) -> tuple[dict | None, int]: ...

    @overload
    def get_api(
        self,
        url: str,
        return_status_code: Literal[False] = ...,
        error_handling: Literal['raise', 'ignore'] = 'raise',
        additional_headers: dict[str, str] = ...,
    ) -> dict | None: ...

    def get_api(
        self,
        url: str,
        return_status_code: bool = False,
        error_handling: Literal['raise', 'ignore'] = 'raise',
        additional_headers: dict[str, str] = None,
    ) -> dict | None | tuple[dict | None, int]:
        """Wrapper function for getting data from the DataQuery

        Args:
            url (str): DataQuery API URL
            return_status_code (bool, optional): Wheter or not to return status code in the response. Defaults to False.
            error_handling (Literal['raise', 'ignore'], optional): whether to 'raise' exception or 'ignore' when there is an error. Defaults to 'raise'.

        Returns:
            dict | None: When return_status_code=False, JSON-encoded API response
            tuple[dict | None, int]: When return_status_code=True, JSON-encoded API response and response code
        """
        logger.debug(f'GET {url}')
        headers = {
            'Authorization': f'Bearer {self.get_oauth_access_token()}',
            'user-agent': self.user_agent,
        }
        if additional_headers:
            headers.update(additional_headers)
        res = requests.get(
            url=url,
            proxies={'https': self.https_proxy} if self.https_proxy else {},
            headers=headers,
            verify=self.verify_tls_certificate,
        )
        logger.info(
            f'Received API response in {res.elapsed.total_seconds()} seconds with response code {res.status_code}'
        )
        try:
            if return_status_code is True:
                return res.json(), res.status_code
            else:
                return res.json()
        except (json.JSONDecodeError, requests.exceptions.RequestException):
            error_message = f'Unable to parse response. Response code: {res.status_code}\nAPI request URL: {res.url}\nResponse: {res.text}'
            logger.critical(error_message)
            if error_handling == 'ignore':
                if return_status_code is True:
                    return None, res.status_code
                else:
                    return None
            else:
                raise_error(error_message)

    def get_oauth_access_token(self, reset: bool = False) -> str:
        """Generate or refresh an access token for DataQuery API access via OAuth.

        Args:
            reset (bool, optional): Whether to reset the OAuth access token. Defaults to False.

        Returns:
            str: The access token for API connection
        """
        # Check if the access token needs to be generated or refreshed
        if (
            reset
            or not self.oauth_access_token
            or not self.oauth_expires_at
            or self.oauth_expires_at - datetime.now(timezone('UTC')) < timedelta(minutes=10)
        ):
            # Generate a new access token
            oauth_data = {
                'client_id': self.client_id,
                'client_secret': self.client_secret.get_secret_value(),
                'aud': 'JPMC:URI:RS-06785-DataQueryExternalApi-PROD',
                'grant_type': 'client_credentials',
            }
            logger.info(f'Generating a new OAuth access token for client_id={self.client_id}')
            oauth_res = requests.post(
                url=OAUTH_SERVER,
                data=oauth_data,
                proxies={'https': self.https_proxy} if self.https_proxy else {},
                headers={'user-agent': self.user_agent},
                verify=self.verify_tls_certificate,
            )
            oauth_res.raise_for_status()
            oauth_res_json = oauth_res.json()
            self.oauth_access_token = oauth_res_json['access_token']
            self.oauth_expires_at = datetime.now(timezone('UTC')) + timedelta(seconds=oauth_res_json['expires_in'])
            logger.info(
                f'Generated an OAuth access token for client_id={self.client_id} in {oauth_res.elapsed.total_seconds():,.2f} seconds. The token expires_at={self.oauth_expires_at:%Y-%m-%d %H:%M:%S%z %Z}{" / " + self.oauth_expires_at.astimezone(timezone(self.preferred_timezone)).strftime("%Y-%m-%d %H:%M:%S%z %Z") if self.preferred_timezone != "UTC" else ""}'
            )
        logger.debug(
            f'Reusing existing token for client_id={self.client_id} which expires_at={self.oauth_expires_at:%Y-%m-%d %H:%M:%S%z %Z}{" / " + self.oauth_expires_at.astimezone(timezone(self.preferred_timezone)).strftime("%Y-%m-%d %H:%M:%S%z %Z") if self.preferred_timezone != "UTC" else ""}'
        )
        return self.oauth_access_token.get_secret_value()

    def get_api_time_series(
        self,
        url: str,
        error_handling: Literal['raise', 'ignore'] = 'raise',
    ) -> dict | None:
        """Helper to get the time series data from DataQuery API

        Args:
            url (str): DataQuery API URL
            error_handling (Literal['raise', 'ignore'], optional): Whether to 'raise' an exception or 'ignore' when there is an error from the API response or parsing. Defaults to 'raise'.

        Returns:
            dict: JSON-encoded `instruments` object
        """
        res, status_code = self.get_api(url=url, return_status_code=True, error_handling=error_handling)
        if res and 'instruments' in res:
            return res['instruments']
        else:
            if error_handling == 'raise':
                error_message = f'Not a valid DataQuery time-series response: `instruments` object not found\nResponse code: {status_code} - API request: {url}\nResponse body: {res}'
                logger.critical(error_message)
                raise_error(error_message)
            else:
                logger.critical(
                    f'Ignored an invalid DataQuery time-series response: `instruments` object not found\nResponse code: {status_code} - API request: {url}\nResponse body: {res}'
                )
                return None


class TimeSeriesExpressionJob(BaseModel, validate_assignment=True, arbitrary_types_allowed=True):
    """A class representing a Time Series Expression Job.

    This class is used to create and manage a job for retrieving time series data using expressions. It provides methods for adding expressions, executing the job, and converting the results to a pandas DataFrame or pivot table.

    Attributes:
        df (pd.DataFrame): The DataFrame containing the job data.
        dq_client (DataQuery): The DataQuery client used for executing the job.
        expressions_per_request (int, optional): The count of expressions to be grouped for each DataQuery API request. Must be between 1 to 20 expressions (inclusive). Defaults to None, which falls back to DataQuery client default.
        start_date (str, optional): `start-date` for DataQuery API request: the start date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to None, which falls back to DataQuery client default.
        end_date (str, optional): `end-date` for DataQuery API request: the end date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to None, which falls back to DataQuery client default.
        calendar (DATAQUERY_CALENDAR, optional): `calendar` for DataQuery API request: time series will return data according to the calendar's working days. Allowed enumerations: ['CAL_WEEKDAYS', 'CAL_ALLDAYS', 'CAL_USBANK', 'CAL_AUSTRALIA', 'CAL_BELGIUM', 'CAL_CANADA', 'CAL_DENMARK', 'CAL_EURO', 'CAL_FINLAND', 'CAL_FRANCE', 'CAL_GERMANY', 'CAL_HONGKONG', 'CAL_IRELAND', 'CAL_ITALY', 'CAL_JAPAN', 'CAL_MALAYSIA', 'CAL_NETHERLANDS', 'CAL_NEWZEALAND', 'CAL_NYSE', 'CAL_PORTUGAL', 'CAL_SAFRICA', 'CAL_SINGAPORE', 'CAL_SPAIN', 'CAL_SWEDEN', 'CAL_SWITZERLAND', 'CAL_USEXCH', 'CAL_UK', 'CALSOF', 'CALTGT', 'CALLIF', 'CAL_EUR_UKFIN', 'CAL_UK_TGT']. Defaults to 'CAL_WEEKDAYS'.
        frequency (DATAQUERY_FREQUENCY, optional): `frequency` for DataQuery API request: the frequency of time series data. Allowed enumerations: ['FREQ_DAY', 'FREQ_INTRA', 'FREQ_WEEK', 'FREQ_MONTH', 'FREQ_QUARTER', 'FREQ_ANN']. Defaults to 'FREQ_DAY'.
        conversion (DATAQUERY_CONVERSION, optional): `conversion` for DataQuery API request: the time series data frequency conversion. Allowed enumerations: ['CONV_LASTBUS_ABS', 'CONV_FIRSTBUS_ABS', 'CONV_LASTBUS_REL', 'CONV_FIRSTBUS_REL', 'CONV_SUM_ABS_SDT', 'CONV_SUM_ABS_EDT', 'CONV_SUM_REL_SDT', 'CONV_SUM_REL_EDT', 'CONV_AVG_ABS_SDT', 'CONV_AVG_ABS_EDT', 'CONV_AVG_REL_SDT', 'CONV_AVG_REL_EDT']. Defaults to 'CONV_LASTBUS_ABS'.
        nan_treatment (DATAQUERY_NAN_TREATMENT, optional): `nan_treatment` for DataQuery API request: missing data point convention for time-series. Time series can have missing data points due to holidays and other factors. Allowed enumerations: ['NA_NOTHING', 'NA_LAST', 'NA_NEXT', 'NA_INTERP']. Defaults to 'NA_NOTHING'.
        data (DATAQUERY_DATA, optional): `data` for DataQuery API request: specify if both reference and time series data (ALL), time series data only (NO_REFERENCE_DATA) or reference data only (REFERENCE_ONLY) should be returned. Allowed enumerations: ['ALL', 'NO_REFERENCE_DATA', 'REFERENCE_ONLY']. Defaults to 'ALL'.
        job_type (str, optional): Built-in type to customize for certain datasets. Allowed enumerations: ['default', 'fxecnvol']. Defaults to None, which falls back to DataQuery client default.

    Methods:
        append_expressions: Append expressions to the time series job.
        drop_expressions: Remove expressions from the job.
        execute: Execute the TimeSeriesExpressionJob.
        has_expressions: Check if the job has each expression provided in the list.
        info: Print a concise summary of the job.
        prepare: Prepares the API requests for the job.
        reset: Reset the all values of the job to the initial state when created with expressions.
        show_value_isna: Return all expressions has either error message and/or no value.
        to_dataframe: Convert the job data to a DataFrame.
        to_expression_list: Return the expressions in the job to a list.
        to_pivot_table: Pivot the job data into a data frame with defined rows and columns.
    """

    df: pd.DataFrame = Field(default=None, repr=False, description='The DataFrame containing the job data')
    """The DataFrame containing the job data"""
    dq_client: DataQuery
    """The DataQuery client used for executing the job"""
    expressions_per_request: int = Field(default=None, ge=1, le=20)
    """The count of expressions to be grouped for each DataQuery API request. Must be between 1 to 20 expressions (inclusive). Defaults to None, which falls back to DataQuery client default."""
    start_date: str = Field(default=None)
    """`start-date` for DataQuery API request: the start date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to None, which falls back to DataQuery client default."""
    end_date: str = Field(default=None)
    """`end-date` for DataQuery API request: the end date of the time series data. Format: `YYYYMMDD` or `TODAY-nX` or `TODAY+nX` where 'n' is an integer and 'X' is one of ['D', 'W', 'M', 'Y']. Defaults to None, which falls back to DataQuery client default."""
    calendar: DATAQUERY_CALENDAR = Field(default=None)
    """`calendar` for DataQuery API request: time series will return data according to the calendar's working days. Allowed enumerations: ['CAL_WEEKDAYS', 'CAL_ALLDAYS', 'CAL_USBANK', 'CAL_AUSTRALIA', 'CAL_BELGIUM', 'CAL_CANADA', 'CAL_DENMARK', 'CAL_EURO', 'CAL_FINLAND', 'CAL_FRANCE', 'CAL_GERMANY', 'CAL_HONGKONG', 'CAL_IRELAND', 'CAL_ITALY', 'CAL_JAPAN', 'CAL_MALAYSIA', 'CAL_NETHERLANDS', 'CAL_NEWZEALAND', 'CAL_NYSE', 'CAL_PORTUGAL', 'CAL_SAFRICA', 'CAL_SINGAPORE', 'CAL_SPAIN', 'CAL_SWEDEN', 'CAL_SWITZERLAND', 'CAL_USEXCH', 'CAL_UK', 'CALSOF', 'CALTGT', 'CALLIF', 'CAL_EUR_UKFIN', 'CAL_UK_TGT']. Defaults to None, which falls back to DataQuery client default."""
    frequency: DATAQUERY_FREQUENCY = Field(default=None)
    """`frequency` for DataQuery API request: the frequency of time series data. Allowed enumerations: ['FREQ_DAY', 'FREQ_INTRA', 'FREQ_WEEK', 'FREQ_MONTH', 'FREQ_QUARTER', 'FREQ_ANN']. Defaults to None, which falls back to DataQuery client default."""
    conversion: DATAQUERY_CONVERSION = Field(default=None)
    """`conversion` for DataQuery API request: the time series data frequency conversion. Allowed enumerations: ['CONV_LASTBUS_ABS', 'CONV_FIRSTBUS_ABS', 'CONV_LASTBUS_REL', 'CONV_FIRSTBUS_REL', 'CONV_SUM_ABS_SDT', 'CONV_SUM_ABS_EDT', 'CONV_SUM_REL_SDT', 'CONV_SUM_REL_EDT', 'CONV_AVG_ABS_SDT', 'CONV_AVG_ABS_EDT', 'CONV_AVG_REL_SDT', 'CONV_AVG_REL_EDT']. Defaults to None, which falls back to DataQuery client default."""
    nan_treatment: DATAQUERY_NAN_TREATMENT = Field(default=None)
    """`nan_treatment` for DataQuery API request: missing data point convention for time-series. Time series can have missing data points due to holidays and other factors. Allowed enumerations: ['NA_NOTHING', 'NA_LAST', 'NA_NEXT', 'NA_INTERP']. Defaults to None, which falls back to DataQuery client default."""
    data: DATAQUERY_DATA = Field(default=None)
    """`data` for DataQuery API request: specify if both reference and time series data (ALL), time series data only (NO_REFERENCE_DATA) or reference data only (REFERENCE_ONLY) should be returned. Allowed enumerations: ['ALL', 'NO_REFERENCE_DATA', 'REFERENCE_ONLY']. Defaults to None, which falls back to DataQuery client default."""
    job_type: Literal['default', 'fxecnvol'] = Field(default='default', exclude=True, frozen=True)
    """Built-in type to customize for certain datasets. Allowed enumerations: ['default', 'fxecnvol']. Defaults to None, which falls back to DataQuery client default."""

    @field_validator(
        'start_date',
        'end_date',
    )
    def _validate_date(cls, v: str, field) -> str:
        """Validate and process the start and end dates for a DataQuery object.

        Args:
            v (str): The date string to be validated and processed.
            field (Field): The field object that represents the start or end date.

        Returns:
            str: The validated and processed date value.
        """
        v = get_absolute_date(v, return_as='as_is')
        logger.info(f'Attribute `{field.field_name}` set to {v!r} for the job')

        if field.field_name == 'start_date':
            sd = v
            ed = field.data['end_date'] or field.data['dq_client'].end_date
        elif field.field_name == 'end_date':
            sd = field.data['start_date'] or field.data['dq_client'].start_date
            ed = v

        days_between = (get_absolute_date(ed) - get_absolute_date(sd)).days

        if days_between > 751:
            logger.warning(
                f'Potential long process time due to date range exceeding two years: {days_between / 365:.01f} years.'
            )
        elif days_between < 0:
            raise_error(
                f'end_date={ed!r} is {-days_between:,} day(s) beyond start_date{sd!r}. Please set the correct date. Or set the start date first.'
            )
        else:
            logger.info(f'Date range: {days_between} day(s).')

        return v

    @field_validator('frequency')
    def _validate_frequency(cls, v, field) -> str:
        if v and v == 'FREQ_INTRA' and not all(expr.startswith('DB(ECN,') for expr in field.data['df'].index):
            raise_error(
                f"Unable to set frequency={v} because the job has expressions that do not provide intra-day data. Currently, only FX ECN Volumes dataset provide intra-day data. Recommend using `.create_fxecnvol_job(frequency='FREQ_INTRA')` to create an FX ECN Volumes job."
            )

        logger.info(f'Job attribute `{field.field_name}` set to {v!r}')
        field.data['df'].loc[:, :] = np.nan
        logger.info('Reset job data successfully')
        return v

    @field_validator(
        'calendar',
        'conversion',
        'nan_treatment',
        'data',
    )
    def _validate_other_fields(cls, v, field):
        logger.info(f'Job attribute `{field.field_name}` set to {v!r}')
        field.data['df'].loc[:, :] = np.nan
        logger.info('Reset job data successfully')
        return v

    def __getitem__(self, key):
        df = self.df
        if isinstance(key, slice):
            return self.model_copy(update={'df': df[key], 'chained': self})
        elif isinstance(key, str):
            return df[key]
        else:
            return self.model_copy(update={'df': df.loc[key], 'chained': self})

    def __getattr__(self, attr):
        return getattr(self.df, attr)

    def __dir__(self):
        return [
            'append_expressions',
            'drop_expressions',
            'execute',
            'has_expressions',
            'info',
            'prepare',
            'reset',
            'show_value_isna',
            'to_dataframe',
            'to_expression_list',
            'to_pivot_table',
        ]

    @overload
    def list_methods(self, return_str: Literal[False]) -> None: ...

    @overload
    def list_methods(self, return_str: Literal[True] = ...) -> str: ...

    def list_methods(self, return_str: bool = False) -> str | None:
        """Object representation to list all available methods."""
        method_table = '\n'.join(
            [
                'Available methods:',
                tabulate(
                    [[v] for v in dir(self)],
                    showindex='always',
                    tablefmt='pretty',
                    stralign='left',
                ),
            ]
        )
        return method_table if return_str else print(method_table)

    def info(self) -> None:
        """Print a concise summary of the job.

        This method prints information about a DataFrame including the index dtype and columns, non-null values and memory usage.
        """
        option_list = [
            'expressions_per_request',
            'start_date',
            'end_date',
            'calendar',
            'frequency',
            'conversion',
            'nan_treatment',
            'data',
        ]
        self_options = self.model_dump(include=option_list)
        client_options = self.dq_client.model_dump(include=option_list)

        job_info = [
            ['Client ID', self.dq_client.client_id],
            ['Job type', self.job_type],
            ['Total expressions', f'{len(self.df):,}'],
            ['Expressions retrieved', f'{self.df["value"].count():,}'],
            ['Total memory usage', self.get_memory_size()],
            [
                'DataFrame memory usage',
                f"{self.get_memory_size('df')} (memory_usage='deep')",
            ],
        ]

        updatable_attributes = [
            [name, self_options.get(name, None), client_options.get(name, None)] for name in option_list
        ]

        print(
            'Job basic information:\n{}\n\nUpdatable attributes:\n{}\n\n-: job value not set, using the Client default value\n\n{}\n'.format(
                tabulate(
                    job_info,
                    headers=['#', 'Option', 'Value'],
                    showindex='always',
                    tablefmt='pretty',
                    colalign=('left', 'left', 'left'),
                ),
                tabulate(
                    updatable_attributes,
                    headers=['#', 'Option name', 'Job value', 'Client default'],
                    showindex='always',
                    missingval='-',
                    tablefmt='pretty',
                    colalign=('left', 'left', 'left', 'left'),
                ),
                self.list_methods(return_str=True),
            )
        )

    def get_memory_size(self, attr_name: str | None = None) -> str:
        """Calculate the memory size of an attribute, or the object itself if no attribute name is provided."""
        if attr_name:
            size_bytes = sys.getsizeof(getattr(self, attr_name, self))
        else:
            size_bytes = sys.getsizeof(self) + sys.getsizeof(getattr(self, 'df', self))

        suffixes = ['B', 'KB', 'MB', 'GB']
        suffix_index = 0

        while size_bytes >= 1024 and suffix_index < len(suffixes) - 1:
            size_bytes /= 1024
            suffix_index += 1

        return f'{size_bytes:.2f} {suffixes[suffix_index]}'

    def reset(self) -> TimeSeriesExpressionJob:
        """Reset the all values of the job to the initial state when created with expressions

        Returns:
            TimeSeriesExpressionJob: The updated TimeSeriesExpressionJob object.

        Example usage:
            ```python
            job = TimeSeriesExpressionJob(expressions=["DB(SET,A)"])
            job.reset()
            ```
        """
        self.df.iloc[:, :] = np.nan
        return self

    @staticmethod
    def _expressions_to_job(
        expressions: str | list[str] | pd.Series[str],
    ) -> pd.DataFrame:
        # Convert a list or series of expressions to start job dataframe
        if isinstance(expressions, str):
            expressions = pd.Series(expressions)
        elif isinstance(expressions, (list, pd.Series)):
            expressions = dedupe_expressions(expressions)
        else:
            raise_error(f'Unsupported type: {type(expressions)}', error_type=TypeError)

        df = pd.DataFrame(
            {
                'expression': expressions,
                'value': np.nan,
                'message': np.nan,
                'group_id': np.nan,
                'group_name': np.nan,
                'label': np.nan,
                'attribute_id': np.nan,
                'attribute_name': np.nan,
                'cusip': np.nan,
                'isin': np.nan,
                'instrument_name': np.nan,
            },
            dtype=object,
        )
        df['expression'] = df['expression'].str.strip()
        return df.set_index('expression')

    def to_expression_list(
        self,
        filter_value: Literal[
            'expression_has_null_value_only',
            'expression_has_value_only',
            'expression_has_error_only',
            'all',
        ] = 'all',
    ) -> list[str]:
        """Return the expressions in the job to a list.

        Args:
            filter_value (Literal["expression_has_null_value_only", "expression_has_value_only", "expression_has_error_only", "all"]): The filter value to be applied. Allowed enumerations: Literal["expression_has_null_value_only", "expression_has_value_only", "expression_has_error_only", "all"]. Defaults to "all".

        Returns:
            list[str]: The list of expressions based on the filter value.
        """
        if filter_value == 'all':
            df = self.df
        if filter_value == 'expression_has_error_only':
            df = self.show_value_isna().df
        if filter_value == 'expression_has_null_value_only':
            df = self.df[self.df['value'].isna()]
        if filter_value == 'expression_has_value_only':
            df = self.df.dropna(subset=['value'])

        return df.index.to_list()

    @overload
    def has_expressions(
        self,
        expressions: str | list[str] | pd.Series[str],
        return_as: Literal['boolean_series'] = ...,
    ) -> pd.Series[bool]: ...

    @overload
    def has_expressions(
        self,
        expressions: str | list[str] | pd.Series[str],
        return_as: Literal['result_dataframe'],
    ) -> pd.DataFrame: ...

    def has_expressions(
        self,
        expressions: str | list[str] | pd.Series[str],
        return_as: Literal['boolean_series', 'result_dataframe'] = 'result_dataframe',
    ) -> pd.Series[bool] | pd.DataFrame:
        """Check if the job has each expression provided in the list

        Args:
            expressions (List[str] | pd.Series): The list of expressions to check
            return_as (str, optional): Whether to return a series of booleans or dataframe of expressions and booleans indicating if each expression is in the job

        Returns:
            pd.Series[bool]: When return_as is "boolean_series", The series of booleans indicating if each expression is in the job
            pd.DataFrame: When return_as is "result_dataframe", The dataframe of expressions and booleans indicating if each expression is in the job
        """
        return_as = _validate_literals(return_as, 'return_as', ['boolean_series', 'result_dataframe'])
        expressions = expressions if isinstance(expressions, pd.Series) else pd.Series(expressions)
        exist_check = expressions.isin(self.index)
        if return_as == 'boolean_series':
            return exist_check
        else:
            return pd.DataFrame({'expression': expressions, 'isin_job': exist_check})

    ### DataFrame - add expressions
    def append_expressions(
        self,
        expressions: str | list[str] | pd.Series[str],
        exist_behavior: Literal['skip', 'raise'] = 'raise',
    ) -> TimeSeriesExpressionJob:
        """Append expressions to the time series job.

        Args:
            expressions (List[str] | pd.Series): The list of expressions to append
            exist_behavior (Literal["skip", "raise"]): Whether to skip appending expressions that already exist in the job or raise an error. Defaults to "raise".

        Returns:
            TimeSeriesExpressionJob: The updated job
        """
        exist_behavior = _validate_literals(exist_behavior, 'exist_behavior', ['skip', 'raise'])

        # dedupe input `expressions` list
        expressions_unique_series = dedupe_expressions(expressions)

        if self.job_type == 'fxecnvol' and not all(expr.startswith('DB(ECN,') for expr in expressions_unique_series):
            non_fx_ecn_volumns_expressions = expressions_unique_series[
                ~np.array([expr.startswith('DB(ECN,') for expr in expressions_unique_series])
            ].to_list()

            raise_error(
                f"Unable to set add non-FX ECN Volumes expressions because job_type=='fxecnvol'. Please remove {non_fx_ecn_volumns_expressions=!r}"
            )

        # check if `expressions` already exists in the dataframe
        exist_check = self.has_expressions(expressions_unique_series, return_as='boolean_series')

        # raise exception when `exist_behavior` is not 'skip'
        if (exist_len := exist_check.sum()) > 0:
            if exist_behavior == 'raise':
                raise_error(
                    f"`expressions` has {exist_len} expression(s) already existed in the job. Please remove them from the `expressions` list. Alternatively, pass `exist_behavior='skip'` to bypass.\nexist_expressions={expressions_unique_series[exist_check].to_list()}"
                )
            if exist_behavior == 'skip':
                logger.info(
                    f'Skipping {exist_len} expression(s) already existed in the job. expressions_skipped={expressions_unique_series[exist_check].to_list()}'
                )

        expressions_to_add = expressions_unique_series[~exist_check]
        if (expressions_to_add_len := len(expressions_to_add)) == 0:
            logger.info('No expression was added to the job.')
            return self

        # add new unique expressions to the dataframe
        df_job = TimeSeriesExpressionJob._expressions_to_job(expressions_unique_series[~exist_check])
        self.df = pd.concat([self.df, df_job])
        logger.info(
            f'Appended {expressions_to_add_len} expressions to the job, which now has {len(self.df.index)} expression(s).'
        )
        return self

    def drop_expressions(
        self,
        expressions: str | list[str],
        exist_behavior: Literal['skip', 'raise'] = 'raise',
        inplace: bool = False,
    ) -> TimeSeriesExpressionJob:
        """Delete expressions from the job.

        Args:
            expressions (str | list[str]): A list of expressions to be deleted.
            inplace (bool, optional): If True, the expressions will be deleted inplace in the job. If False, a new job will be returned with the expressions deleted. Defaults to False.
            exist_behavior (Literal["skip", "raise"], optional): Whether to skip deleting expressions that do not exist in the job or raise an error. Defaults to "raise".

        Returns:
            TimeSeriesExpressionJob

        Raises:
            ValueError: If any of the expressions in the list are not found in the dataframe.

        """
        exist_behavior = _validate_literals(exist_behavior, 'exist_behavior', ['skip', 'raise'])

        # dedupe input `expressions` list
        expressions_unique_series = dedupe_expressions(expressions)

        # check if `expressions` already exists in the dataframe
        check_results = self.has_expressions(expressions_unique_series, return_as='boolean_series')

        len_results = len(check_results)
        len_isin = check_results.sum()

        if (len_notin := len_results - len_isin) > 0:
            notin_list = expressions_unique_series[~check_results].to_list()
            if exist_behavior == 'raise':
                raise_error(
                    f"{len_notin:,} expression(s) not found in the job. Please remove {notin_list} from the `expressions`. Or set `exist_behavior='skip'` to bypass."
                )
            if exist_behavior == 'skip':
                logger.info(
                    f'Skipping {len_notin:,} expression(s) not found in the job. expressions_skipped={notin_list!r}'
                )

        if len_isin == 0:
            logger.info('No expressions to drop')
            return self

        if inplace is True:
            logger.info(
                f'Dropped {len_results} expressions from the job, which now has {len(self.df.index)} expression(s).'
            )
        else:
            logger.info(
                f'{len_results} expressions from the job is matched to drop, but it is not executed becaluse {inplace=!r}'
            )

        self.df.drop(index=expressions_unique_series.to_list(), inplace=True)

        return self

    @overload
    def prepare(
        self,
        filter_value: Literal[
            'expression_has_null_value_only',
            'expression_has_value_only',
            'expression_has_error_only',
            'all',
        ] = ...,
        alert_long_requests: Literal['raise', 'ignore'] = ...,
        include_expression_groupings: Literal[False] | None = ...,
    ) -> list[str]: ...

    @overload
    def prepare(
        self,
        filter_value: Literal[
            'expression_has_null_value_only',
            'expression_has_value_only',
            'expression_has_error_only',
            'all',
        ] = ...,
        alert_long_requests: Literal['raise', 'ignore'] = ...,
        *,
        include_expression_groupings: Literal[True],
    ) -> tuple[list[str], list[list[str]], list[list[str]]]: ...

    def prepare(
        self,
        filter_value: Literal[
            'expression_has_null_value_only',
            'expression_has_value_only',
            'expression_has_error_only',
            'all',
        ] = 'expression_has_null_value_only',
        alert_long_requests: Literal['raise', 'ignore'] = 'raise',
        include_expression_groupings: bool | None = False,
    ) -> list[str] | tuple[list[str], list[list[str]], list[list[str]]]:
        """Prepares the API requests for the job.

        Args:
            filter_value (Literal['expression_has_null_value_only', 'expression_has_value_only', 'expression_has_error_only', 'all'], optional): The filter value to determine which expressions to include in the API requests. Defaults to 'expression_has_null_value_only'.
            alert_long_requests (Literal['raise', 'ignore'], optional): The alert behavior for long requests. Defaults to 'raise'.
            include_expression_groupings (bool, optional): Whether to include the expression groupings in the return value. Defaults to False.

        Returns:
            list[str]: When `include_expression_groupings=False`, returns a list of expressions.
            tuple[list[str], list[list[str]], list[list[str]]]: When `include_expression_groupings=True`, returns a tuple of (expressions, expression_groupings, expression_grouping_expressions).

        Raises:
            KeyError: If the number of API requests exceeds 200 and alert_long_requests is set to 'raise'.
        """
        filter_value = _validate_literals(
            filter_value,
            'filter_value',
            [
                'expression_has_null_value_only',
                'expression_has_value_only',
                'expression_has_error_only',
                'all',
            ],
        )
        alert_long_requests = _validate_literals(alert_long_requests, 'alert_long_requests', ['raise', 'ignore'])

        expressions_per_request = self.expressions_per_request or self.dq_client.expressions_per_request
        start_date = start_date = self.start_date or self.dq_client.start_date
        end_date = end_date = self.end_date or self.dq_client.end_date
        data = self.data or self.dq_client.data
        calendar = self.calendar or self.dq_client.calendar
        nan_treatment = self.nan_treatment or self.dq_client.nan_treatment
        frequency = self.frequency or self.dq_client.frequency

        expression_list = self.to_expression_list(filter_value=filter_value)
        len_expressions = len(expression_list)

        logger.debug(
            f'Preparing for API request(s) for {len_expressions} expression(s). Parameters: {filter_value=}, {expressions_per_request=}, {start_date=}, {end_date=}, {data=}, {nan_treatment=}, {frequency=}, {calendar=}'
        )

        url_params_static = urlencode(
            query={
                'data': data,
                'calendar': calendar,
                'nan-treatment': nan_treatment,
                'frequency': frequency,
            },
            doseq=True,
            quote_via=quote,
        )
        url_params_static_len = len(url_params_static)
        url_len_limit = 1919  # 2060 - 141 ("https://api-developer.jpmorgan.com/research/dataquery-authe/api/v2/expressions/time-series?" + place holders for dates)
        url_len_allowed = url_len_limit - url_params_static_len

        expression_list_lists: list[list[str]] = []
        expression_url_str_list: list[str] = []
        current_expression_list: list[str] = []
        current_url_str = ''
        current_url_str_len = 0

        for expr in expression_list:
            expr_encoded = urlencode(
                query={'expressions': expr},
                quote_via=quote,
            )
            expr_encoded_len = len(expr_encoded)
            if (
                len(current_expression_list) >= expressions_per_request
                or current_url_str_len + expr_encoded_len >= url_len_allowed
            ):
                expression_list_lists.append(current_expression_list)
                expression_url_str_list.append(current_url_str)
                current_expression_list = []
                current_url_str = ''
                current_url_str_len = 0
            current_expression_list.append(expr)
            current_url_str = '&'.join([current_url_str, expr_encoded]) if current_url_str != '' else expr_encoded
            current_url_str_len += expr_encoded_len

        if current_url_str:
            expression_list_lists.append(current_expression_list)
            expression_url_str_list.append(current_url_str)

        start_date_dt = get_absolute_date(start_date)
        end_date_dt = get_absolute_date(end_date)
        days_between = (end_date_dt - start_date_dt).days

        time_now = convert_relative_date(date_str='NOW')

        # set max end_date as today to ensure best performance
        if end_date_dt > time_now + pd.offsets.BusinessDay(n=1):
            end_date_dt = time_now + pd.offsets.BusinessDay(n=1)
            logger.info(f'`end_date` is beyond calendar date today. Set `end_date={end_date_dt}` instead.')

        date_interval = (
            timedelta(days=6)
            if frequency == 'FREQ_INTRA'
            else timedelta(days=20)
            if self.job_type == 'fxecnvol'
            else relativedelta(years=2)
        )

        if days_between == 0:
            date_ranges = [[start_date_dt.strftime('%Y%m%d'), end_date_dt.strftime('%Y%m%d')]]
        else:
            date_ranges: list[list[str]] = []
            inter_date = get_absolute_date(end_date_dt)
            while start_date_dt < inter_date:
                date_ranges.append(
                    [
                        (inter_date - date_interval).strftime('%Y%m%d')
                        if self.job_type == 'fxecnvol'
                        else (inter_date - date_interval + timedelta(days=1)).strftime('%Y%m%d'),
                        inter_date.strftime('%Y%m%d'),
                    ]
                )
                inter_date = inter_date - date_interval

            date_ranges[-1][0] = start_date_dt.strftime('%Y%m%d')

        url_list: list[str] = []

        for expr_url, date_range in itertools.product(expression_url_str_list, date_ranges):
            url_list.append(
                f'{DATAQUERY_SERVER}/expressions/time-series?{expr_url}&start-date={date_range[0]}&end-date={date_range[1]}&{url_params_static}'
            )

        len_urls = len(url_list)
        logger.info(
            f'Prepared {len_urls:,} API requests for {len_expressions:,} expressions of {days_between // 365} year(s) {days_between % 365} day(s): start_date={start_date_dt:%Y%m%d}, end_date={end_date_dt:%Y%m%d}'
        )
        if len_urls > 200 and alert_long_requests == 'raise':
            raise_error(
                f"The execution has {len_urls:,} API requests for {len_expressions:,} expressions, spanning over {days_between // 365} year(s) {days_between % 365} day(s). The processing time is expected to be long. If you want to ignore this alert and proceed, please set `alert_long_requests='ignore'` for the `.execution().",
                logging.CRITICAL,
                KeyError,
            )

        if include_expression_groupings:
            return url_list, expression_list_lists, date_ranges
        else:
            return url_list

    def execute(
        self,
        filter_value: Literal[
            'expression_has_null_value_only',
            'expression_has_value_only',
            'expression_has_error_only',
            'all',
        ] = 'expression_has_null_value_only',
        alert_long_requests: Literal['raise', 'ignore'] = 'raise',
        offset_request: int = 0,
        error_handling: Literal['raise', 'ignore'] = 'raise',
    ) -> TimeSeriesExpressionJob:
        """Execute the TimeSeriesExpressionJob.

        This method executes the TimeSeriesExpressionJob by sending API requests to retrieve data for the specified expressions. It prepares the API requests, sends them, and processes the API responses to store the results in the job.

        Args:
            filter_value (Literal['expression_has_null_value_only', 'expression_has_value_only', 'expression_has_error_only', 'all'], optional): The filter value to determine which expressions to include in the execution. Defaults to 'expression_has_null_value_only'.
            alert_long_requests (Literal['raise', 'ignore'], optional): The alert behavior for long requests. If set to 'raise', a warning will be raised for long requests. If set to 'ignore', long requests will be ignored. Defaults to 'raise'.
            offset_request (int, optional): The offset the number of API request(s). Defaults to 0.
            error_handling (Literal['raise', 'ignore'], optional): Whether to 'raise' an exception or 'ignore' when there is an error from the API response or parsing. Defaults to 'raise'.

        Returns:
            TimeSeriesExpressionJob: The updated TimeSeriesExpressionJob object.
        """
        filter_value = _validate_literals(
            filter_value,
            'filter_value',
            [
                'expression_has_null_value_only',
                'expression_has_value_only',
                'expression_has_error_only',
                'all',
            ],
        )
        alert_long_requests = _validate_literals(alert_long_requests, 'alert_long_requests', ['raise', 'ignore'])

        logger.info('Execution started')
        url_list = self.prepare(filter_value=filter_value, alert_long_requests=alert_long_requests)
        url_count = len(url_list)
        if url_count == 0:
            logger.warning('No expression is requested. Change `filter_value` if it is not expected.')
            return self
        if offset_request >= url_count:
            raise_error(
                f'`offset_request` exceeds the API URL request count. {offset_request=}, api_request_count={url_count}'
            )

        if offset_request:
            url_list = url_list[offset_request:]
            url_count = len(url_list)
            logger.info(f'Offset API request by {offset_request:,}')

        results = []
        try:
            for index, url in enumerate(url_list):
                logger.info(f'Sending {index + 1}/{url_count} API request')
                instruments = self.dq_client.get_api_time_series(url=url, error_handling=error_handling)
                if instruments:
                    results.extend(instruments)
        except Exception:
            if error_handling == 'raise':
                if len(results) > 0:
                    logger.critical(
                        f'API process terminated unexpectedly. Trying to save {len(results):,} entries of data retrieved so far.'
                    )
                    self._execute_save(results)
                else:
                    logger.critical('API process terminated unexpectedly. No data retrieved so far.')
                error_message = 'API process terminated because the recent API returned invalid response. Please look into the log for details. To retry, please rerun `.execute()`'
                logger.critical(error_message)
                raise_error(error_message)

        if len(results) > 0:
            return self._execute_save(results)
        else:
            logger.critical('No additional data retrieved')
            return self

    def _execute_save(self, results: list) -> TimeSeriesExpressionJob:
        """Save API request results to the job.

        Args:
            results (list): API request results

        Returns:
            TimeSeriesExpressionJob: The updated TimeSeriesExpressionJob object.
        """
        headers_dict = {
            # v2 time-series
            'group.group-id': 'group_id',
            'group.group-name': 'group_name',
            'instrument-cusip': 'cusip',
            'instrument-isin': 'isin',
            # v2 /group/attributes
            'attribute-id': 'attribute_id',
            'attribute-name': 'attribute_name',
            'time-series': 'value',
            'instrument-id': 'instrument_id',
            'instrument-name': 'instrument_name',
        }
        logger.info('Processing API responses... This may take a few seconds depending on the size of requests.')
        logger.debug('Normalizing API response and storing results to the job')
        df = pd.json_normalize(
            results,
            record_path=['attributes'],
            meta=[
                ['instrument-name'],
                ['group', 'group-id'],
                ['group', 'group-name'],
                ['instrument-isin'],
                ['instrument-cusip'],
            ],
            errors='ignore',
        ).rename(columns=headers_dict)
        logger.debug('Consolidating API responses by expressions')
        df = df.groupby('expression').agg(
            {
                col: lambda x: (
                    np.nan
                    if x.dropna().empty
                    else sum(x.dropna(), [])
                    if x.name == 'value'
                    else x.dropna().iloc[0]
                    if x.dropna().nunique() == 1
                    else json.dumps(list(set(x.dropna().to_list())))
                )
                for col in df.columns
            }
        )

        df_missing = df[df['value'].isnull()]
        len_df_missing = len(df_missing)
        if len_df_missing > 0:
            logger.critical(
                f'Missing data: {len_df_missing} {"expression" if len_df_missing == 1 else "expressions"}. Run `.show_value_isna()` for the job to see the list.'
            )
        else:
            logger.info(f'Retrieved data successfully for {len(df):,} expression(s)')

        logger.debug('Updating the job results')
        self.update(df)
        if hasattr(self, 'chained'):
            self.chained.update(df)
        logger.info('Execution completed')
        return self

    def show_value_isna(
        self,
        include_error_message_only: bool = False,
        filter_value: Literal[
            'expression_has_message_or_value_is_null',
            'expression_has_message',
            'expression_value_isnull',
        ] = 'expression_has_message_or_value_is_null',
    ) -> TimeSeriesExpressionJob:
        """Return all expressions has either error message and/or no value"""
        filter_value = _validate_literals(
            filter_value,
            'filter_value',
            [
                'expression_has_message_or_value_is_null',
                'expression_has_message',
                'expression_value_isnull',
            ],
        )

        if include_error_message_only:
            logger.warn(
                '`include_error_message_only` will be deprecated and replaced by `filter_value` in the next mintor release 1.1.0',
            )
            return self[self['message'].notnull()]

        if filter_value == 'expression_has_message':
            return self[self['message'].notnull()]

        if filter_value == 'expression_value_isnull':
            return self[self['value'].isnull()]

        return self[(self['value'].isnull()) | (self['message'].notnull())]

    def to_dataframe(
        self,
        expressions: list[str] | pd.Series[str] | None = None,
        filter_value: Literal[
            'all',
            'date_has_value_only',
            'date_has_null_value_only',
            'date_has_numeric_value_only',
            'date_has_non_numeric_value_only',
            'expression_has_value_only',
            'expression_value_isnull',
        ] = 'all',
        date_range_start: str | datetime | pd.Timestamp | None = None,
        date_range_end: str | datetime | Literal['NOW'] | None = None,
        include_reference_data: list[JOB_REF_DATA_DEFAULT] | JOB_REF_DATA_DEFAULT | Literal['all'] = 'all',
        date_conversion: Literal['as_is', 'datetime', 'str_format'] = 'as_is',
        str_format: str = '%Y%m%d %H:%M %Z',
        dropna_columns: bool = False,
        preferred_timezone: str = None,
    ) -> pd.DataFrame:
        """Convert the job to a data frame.

        Args:
            expressions (list[str] | pd.Series[str] | None, optional): List of expressions to filter the reulsts. Defaults to None.
            filter_value (Literal["all", "date_has_value_only", "date_has_null_value_only", "date_has_numeric_value_only", "date_has_non_numeric_value_only", "expression_has_value_only", "expression_value_isnull"]): Filter value. Defaults to "all".
            date_range_start (str | datetime | pd.Timestamp | None, optional): Date range start for the data frame. Defaults to None.
            date_range_end (str | datetime | Literal['NOW'] | None, optional): Date range end for the data frame. Defaults to None.
            include_reference_data (list[JOB_REF_DATA_DEFAULT] | JOB_REF_DATA_DEFAULT | Literal["all"], optional): Reference data from the job to include in the data frame. Defaults to "all".
            date_conversion (Literal["as_is", "datetime", "str_format"], optional): Date conversion type. Defaults to "as_is".
            str_format (str, optional): The string format for the time. Defualts to '%Y%m%d %H:%M %Z'.
            dropna_columns (bool, optional): Drop columns if all values are null. Defaults to False.
            preferred_timezone (str, optional): Preferred timezone. Defaults to None, which will fall back to the DataQuery preferred_timezone default.

        Returns:
            pd.DataFrame: Data frame
        """
        filter_value = _validate_literals(
            filter_value,
            'filter_value',
            [
                'all',
                'date_has_value_only',
                'date_has_null_value_only',
                'date _has_numeric_value_only',
                'date_has_non_numeric_value_only',
                'expression_has_value_only',
                'expression_value_isnull',
            ],
        )
        date_conversion = _validate_literals(date_conversion, 'date_conversion', ['as_is', 'datetime', 'str_format'])
        # Default list of `include_reference_data`
        allowed_ref_data = list(
            get_args(JOB_REF_DATA_FXECNVOL if self.job_type == 'fxecnvol' else JOB_REF_DATA_DEFAULT)
        )
        if include_reference_data == 'all' or include_reference_data is None or include_reference_data == []:
            include_reference_data = allowed_ref_data
        else:
            include_reference_data = _validate_literals(
                [include_reference_data] if isinstance(include_reference_data, str) else include_reference_data,
                'include_reference_data',
                allowed_ref_data,
            )

        is_job_intraday = self.frequency == 'FREQ_INTRA' or (
            self.frequency is None and self.dq_client.frequency == 'FREQ_INTRA'
        )
        preferred_timezone = preferred_timezone or self.dq_client.preferred_timezone

        # Convert start and end dates to datetime
        date_range_start_dt = (
            get_absolute_date(
                date_range_start,
                to_timezone=preferred_timezone,
            )
            if date_range_start
            else None
        )

        date_range_end_dt = (
            get_absolute_date(
                date_range_end,
                to_timezone=preferred_timezone,
            )
            if date_range_end
            else None
        )

        # Adjust end_dt to 23:59:59 if intraday
        if (
            date_range_end_dt
            and is_job_intraday
            and date_range_end_dt.hour == 0
            and date_range_end_dt.minute == 0
            and date_range_end_dt.second == 0
        ):
            date_range_end_dt = date_range_end_dt.replace(hour=23, minute=59, second=59)

        if (
            date_range_start_dt
            and date_range_end_dt
            and ((time_difference := (date_range_start_dt - date_range_end_dt)) > timedelta(seconds=0))
        ):
            raise_error(
                f'date_range_start is {time_difference.days:,} day(s) and {time_difference.seconds // 3600:,.1f} hour(s) ahead of date_range_end. {date_range_start=!r}, {date_range_end=!r}'
            )

        if len(self.show_value_isna(filter_value='expression_value_isnull').df) == len(self.df):
            raise_error(
                'Unable to covert because none of the expressions have any time series data. Maybe you did not execute? Run `.execute()` to retrieve data.'
            )

        start_date = self.start_date or self.dq_client.start_date
        end_date = self.end_date or self.dq_client.end_date
        count_days = (
            get_absolute_date(
                end_date,
                to_timezone=preferred_timezone,
            )
            - get_absolute_date(
                start_date,
                to_timezone=preferred_timezone,
            )
        ).days

        if filter_value == 'all':
            df = self.df
        elif filter_value == 'expression_value_isnull':
            df = self.df[self.df['value'].isnull()]
        else:
            df = self.df[self.df['value'].notnull()]

        if len(df) == 0:
            logger.warning('Emtpy dataframe')
            return df

        if expressions and (expressions := dedupe_expressions(expressions)):
            df = df[df.index.isin(expressions)]

        logger.info(
            f'Pre-processing: converting {len(df):,.0f} expression(s) of {count_days:,.0f} day(s) values with {filter_value=!r} to a dataframe by date, ranging from {start_date=!r} to {end_date=!r}. This may take a while depending the size of expressions and date range.'
        )

        df = df.explode('value')

        if self.job_type == 'fxecnvol':
            df.dropna(how='all', axis='columns', inplace=True)
            df[['currency_pair', 'attribute']] = df.index.to_series().str.extract(r'DB\(ECN,([^,]+)\.\.([^)]+)\)')
            df['attribute'] = df['attribute'].replace('ECNVOLNDF', 'ECNVOL')

        if dropna_columns:
            df.dropna(how='all', axis='columns', inplace=True)

        # return df

        null_values = df['value'].isnull()
        df.loc[null_values, 'value'] = df.loc[null_values, 'value'].apply(lambda x: (np.nan, np.nan))
        df[['date', 'value']] = pd.DataFrame(df['value'].to_list(), index=df.index)

        # Convert df.date to datetime
        if is_job_intraday:
            df['date_dt'] = pd.to_datetime(
                pd.to_numeric(df['date'], errors='coerce'),
                errors='coerce',
                utc=True,
                unit='s',
            )
            df['date_dt'] = df['date_dt'].dt.tz_convert(preferred_timezone)
        else:
            df['date_dt'] = pd.to_datetime(df['date'], errors='coerce', utc=True)

        if date_range_start:
            df = df[df['date_dt'] >= date_range_start_dt]

        if date_range_end:
            df = df[df['date_dt'] <= date_range_end_dt]

        if len(df) == 0:
            logger.warning('Emtpy dataframe')
            return df

        non_numeric = pd.to_numeric(df['value'], errors='coerce').isnull()
        if filter_value == 'date_has_non_numeric_value_only':
            df = df[non_numeric]
        if filter_value == 'date_has_numeric_value_only':
            df = df[~non_numeric]

        if filter_value == 'date_has_value_only':
            df = df[df['value'].notnull()]
        if filter_value == 'date_has_null_value_only':
            df = df[df['value'].isnull()]

        if len(df) == 0:
            logger.warning('Emtpy dataframe')
            return df

        if self.job_type == 'default':
            df = df[
                ['date', 'value', 'date_dt']
                + [col for col in include_reference_data if col not in ['date', 'value', 'expression']]
            ]
        if self.job_type == 'fxecnvol':
            df = df[['date', 'value'] + [col for col in df.columns if col not in ['date', 'value', 'expression']]]
            df.dropna(axis='index', how='any', inplace=True)
            df = df[~(df['date'].astype('str') + df.index.get_level_values(0)).duplicated()]

        if date_conversion == 'datetime':
            df['date'] = df['date_dt']

        if date_conversion == 'str_format':
            df['date'] = df['date_dt'].dt.strftime(str_format)

        try:
            df['value'] = df['value'].astype('float64')
        except Exception:
            non_floats_ser = df[df['value'].notnull()]
            non_floats_list = non_floats_ser[pd.to_numeric(non_floats_ser['value'], errors='coerce').isnull()][
                'value'
            ].drop_duplicates()
            logger.warning(
                f'`value` column has {len(non_floats_list)} non-float value(s). Some of non-float values (e.g. ISIN, CUSIP IDs) are static so it is recommeneded for one-off retrival.\n{len(non_floats_list)} non-float values:\n{non_floats_list}'
            )

        return df.drop(labels=['date_dt'], axis='columns')

    def to_pivot_table(
        self,
        expressions: list[str] | pd.Series[str] | None = None,
        filter_value: Literal[
            'all',
            'date_has_value_only',
            'date_has_null_value_only',
            'date_has_numeric_value_only',
            'date_has_non_numeric_value_only',
            'expression_has_value_only',
        ] = 'all',
        date_range_start: str | datetime | pd.Timestamp | None = None,
        date_range_end: str | datetime | pd.Timestamp | None = None,
        rows: list[JOB_REF_DATA_DEFAULT]
        | list[JOB_REF_DATA_FXECNVOL]
        | JOB_REF_DATA_DEFAULT
        | JOB_REF_DATA_FXECNVOL
        | None = None,
        columns: list[JOB_REF_DATA_DEFAULT]
        | list[JOB_REF_DATA_FXECNVOL]
        | JOB_REF_DATA_DEFAULT
        | JOB_REF_DATA_FXECNVOL
        | None = None,
        date_conversion: Literal['as_is', 'datetime', 'str_format'] = 'as_is',
        str_format: str = '%Y%m%d %H:%M %Z',
        dropna_columns: bool = False,
        aggfunc: str = 'mean',
        normalize_each: Literal['row', 'column'] | None = None,
        preferred_timezone: str = None,
        date_ascending_order: bool = True,
    ) -> pd.DataFrame:
        """Pivot the job data into a data frame with defined rows and columns.

        Args:
            expressions (list[str] | pd.Series[str] | None, optional): List of expressions to include in the pivot table. Defaults to None.
            filter_value (Literal["all", "date_has_value_only", "date_has_null_value_only", "date_has_numeric_value_only", "date_has_non_numeric_value_only", "expression_has_value_only"], optional): Filter value for the pivot table. Allowed values: ["all", "date_has_value_only", "date_has_null_value_only", "date_has_numeric_value_only", "date_has_non_numeric_value_only", "expression_has_value_only"]. Defaults to "all".
            date_range_start (str | datetime | pd.Timestamp | None, optional): Start date for the pivot table. Defaults to None.
            date_range_end (str | datetime | pd.Timestamp | None, optional): End date for the pivot table. Defaults to None.
            rows (list[JOB_REF_DATA_DEFAULT] | list[JOB_REF_DATA_FXECNVOL] | JOB_REF_DATA_DEFAULT | JOB_REF_DATA_FXECNVOL | None, optional): List of rows for the pivot table. Defaults to ["expression"].
            columns (list[JOB_REF_DATA_DEFAULT] | list[JOB_REF_DATA_FXECNVOL] | JOB_REF_DATA_DEFAULT | JOB_REF_DATA_FXECNVOL | None, optional): List of columns for the pivot table. Defaults to ["date"].
            date_conversion (Literal["as_is", "datetime", "str_format"], optional): Date conversion type. Allowed values: ["as_is", "datetime", "str_format"]. Defaults to "as_is".
            str_format (str, optional): String format for date conversion. Defaults to "%Y%m%d %H:%M %Z".
            dropna_columns (bool, optional): Whether to drop columns with NaN values. Defaults to False.
            aggfunc (str, optional): Aggregation function for pivot table. Defaults to "mean".
            normalize_each (Literal["row", "column"] | None, optional): Normalization method for pivot table. Allowed values are "row", "column". Defaults to None.
            preferred_timezone (str, optional): Preferred timezone for the pivot table. Defaults to "UTC".
            date_ascending_order (bool, optional): Whether to sort the dates in ascending order. Defaults to True.

        Returns:
            pd.DataFrame: The generated pivot table.
        """
        filter_value = _validate_literals(
            filter_value,
            'filter_value',
            [
                'all',
                'date_has_value_only',
                'date_has_null_value_only',
                'date_has_numeric_value_only',
                'date_has_non_numeric_value_only',
                'expression_has_value_only',
                'expression_value_isnull',
            ],
        )
        date_conversion = _validate_literals(date_conversion, 'date_conversion', ['as_is', 'datetime', 'str_format'])
        normalize_each = _validate_literals(normalize_each, 'normalize_each', ['row', 'column', None])

        allowed_ref_data = (
            get_args(JOB_REF_DATA_FXECNVOL) if self.job_type == 'fxecnvol' else get_args(JOB_REF_DATA_DEFAULT)
        )

        rows = _validate_literals([rows] if isinstance(rows, str) else rows, 'rows', allowed_ref_data) or ['expression']

        columns = _validate_literals(
            [columns] if isinstance(columns, str) else columns,
            'columns',
            allowed_ref_data,
        ) or ['date']

        include_reference_data = [v for v in rows + columns if v not in ['expression', 'date']]

        preferred_timezone = preferred_timezone or self.dq_client.preferred_timezone

        df = self.to_dataframe(
            expressions=expressions,
            date_range_start=date_range_start,
            date_range_end=date_range_end,
            include_reference_data=include_reference_data,
            date_conversion=date_conversion or 'as_is',
            str_format=str_format or '%Y%m%d',
            filter_value=filter_value or 'all',
            dropna_columns=dropna_columns,
            preferred_timezone=preferred_timezone,
        )
        if self.job_type == 'default':
            for col in include_reference_data:
                df[col] = df[col].apply(lambda x: tuple(x) if isinstance(x, list) else x)
        df = df.pivot_table(
            index=rows,
            columns=columns,
            values='value',
            aggfunc=lambda x: pivot_aggfunc(x, aggfunc),
            dropna=dropna_columns,
        )
        if np.nan in df.columns:
            df.drop(axis='columns', labels=np.nan, inplace=True)
        if np.nan in df.index:
            df.drop(axis='index', labels=np.nan, inplace=True)
        if not date_ascending_order and ('date' in df.columns.names or 'date' in df.index.names):
            df.sort_index(
                axis='columns' if 'date' in df.columns.names else 'index',
                level=['date'],
                ascending=date_ascending_order,
                inplace=True,
            )
        if normalize_each:
            axis = 1 if normalize_each == 'row' else 0
            try:
                df = df.div(df.max(axis=axis), axis=1 - axis)
            except Exception as e:
                error_message = 'All `value` need to be float or integer to normalize.'
                raise_error(error_message, logging.CRITICAL, TypeError, e)

        return df
