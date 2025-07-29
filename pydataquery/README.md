# PyDataQuery

PyDataQuery is a Python starter for DataQuery API end-users.

Key features and capabilities:

- **Seamless integration:** enter your OAuth client_id and client_secret, followed by a list of expressions, and you are good to go!
- **Best practices out-of-the-box**: auto-split expressions into multiple API requests, rate limiting by design, output as a data frame, loggings for debugging
- **Built-in API documentation**: prompting available enumerations for each API parameter (an Integrated Development Editor like VS Code or PyCharm required)
- **Typical error & exception handling**: built-in logic to address errors and exceptions
- **Dataset-specific helper**: FX ECN Volumes intra-day data (more coming)

_Note: for JPMaQS usage, please visit [https://markets.jpmorgan.com/#jpmaqs](https://markets.jpmorgan.com/#jpmaqs) for the dataset-specific library._

_Note for JPM users: Currently PyDataQuery is only available for external clients because and external JPM account is required. An internal version will be published in near future. Thank you for your patience._


## Pre-requisite

### API Credentials
Valid client_id and client_secret are required. You can generate it from
[https://developer.jpmorgan.com/projects](https://developer.jpmorgan.com/projects).

DataQuery API is a premium service that requires a subscription. If you are looking to on-board, please reach out to
[DataQuery_PyDataQuery@jpmorgan.com](mailto:DataQuery_PyDataQuery@jpmorgan.com).

### Environment Dependencies
The minimum Python version is `3.9`. Please refer to the `requirements.txt` in the library for the package dependencies.

## Installation

Currently, PyDataQuery is only available to install from source.

1. Download the source code from J.P. Morgan API Store (J.P. Morgan Markets log in is required): [pydataquery-latest.zip](https://developer.jpmorgan.com/api/v0/items/dataquery_api/attachments/pydataquery-latest.zip)
2. Unzip the folder `pydataquery` into your project root
3. Install in Terminal with:

```shell
pip install -e pydataquery
```

_Note: If you don't have [pip](https://pip.pypa.io/en/stable/installation/) installed, this [Python installation guide](https://docs.python-guide.org/starting/installation/) can guide you through the process._

## Documentations

PyDataQuery's full documentation is in `pydataquery/site/index.html`, which can be opened in any web browser. Use below documentations to try out PyDataQuery and adapt to your use cases.

- Run through `5-minute Guide` to get a taste of PyDataQuery. The Jupyter Notebook can be found at `pydataquery/site/get-started/5-minute-guide.ipynb`.
- `PyDataQuery Documentation` provides in-depth description of PyDataQuery classes and methods
- `IDE Setup` offers opinionated set up for the Integrated Development Environments
- `Migration Guide` helps you identify potential route to leverage PyDataQuery in your processes
- `FAQ` lists frequently asked questions that you might have questions for

## Examples

### Generic expressions

```py
# 0. Import PyDataQuery
from pydataquery import DataQuery

# 1. Create a DataQuery client
dq = DataQuery(
    client_id='YOUR_CLIENT_ID',
    client_secret='YOUR_CLIENT_SECRET',
    https_proxy='YOUR_PROXY'
)

# 2. Create a job
job = dq.create_job(
    expressions=['ROLLING FRONT AG  MONTH']
)

# 3. Execute the job
job.execute()

# 4.1 Convert the job to a data frame
df = job.to_dataframe()

# 4.2 Or convert the job to a data frame of a pivot table
df_pivot = job.to_pivot_table()


# (Optional) Export the data frame

### Not recommended for a large data frame as the size will be large
df.to_csv('df_csv.csv')

### `pip install fastparquet` is required. Recommended for data post-processing and analysis in Python
df.to_parquet('df_parquet.parquet', engine='fastparquet')

#### `pip install XlsxWriter` is required
df.to_excel('df_excel.xlsx')
```

### FX ECN Volumes

```py
# 0. Import PyDataQuery
from pydataquery import DataQuery

# 1. Create a client if not existed
dq = DataQuery(
    client_id='YOUR_CLIENT_ID',
    client_secret='YOUR_CLIENT_SECRET',
    https_proxy='YOUR_PROXY'
)

# 2. Create a job for FX ECN Volumes
job_fxecnvol = dq.create_fxecnvol_job(
    attributes=['ECNVOL', 'AVGSPRD'],
    ccys=['EURGBP', 'USDJPY', 'GBPUSD'],
    ndfccys=['USDBRL'],
)

# (Optional) Change frequency to intraday as needed
job_fxecnvol.frequency = 'FREQ_INTRA'

# 3. Execute the job
job_fxecnvol.execute()

# 4.1 Convert the job to a data frame
df_fxecnvol = job_fxecnvol.to_dataframe()

# 4.2 Or convert the job to a data frame of a pivot table
df_fxecnvol_pivot = job_fxecnvol.to_pivot_table()


# (Optional) Export the data frame

### Not recommended for a large data frame as the size will be large
df_fxecnvol_pivot.to_csv('df_fxecnvol_pivot_csv.csv')

### `pip install fastparquet` is required. Recommended for data post-processing and analysis in Python
df_fxecnvol_pivot.to_parquet('df_fxecnvol_pivot_parquet.parquet', engine='fastparquet')

#### `pip install XlsxWriter` is required
df_fxecnvol_pivot.to_excel('df_fxecnvol_pivot_excel.xlsx')
```


## Roadmap

We will be improving and adding more features to PyDataQuery. For any feedback or suggestion, please reach out to [DataQuery_PyDataQuery@jpmorgan.com](mailto:DataQuery_PyDataQuery@jpmorgan.com). We would love to hear from you.

Below is the high-level feature and roadmap:

### Data Retrieval
- [x] Get DataQuery time-series data by expressions
- [ ] Get DataQuery grid data by expressions
- [ ] Get DataQuery by group and instruments

### Features
- [x] Rate limit
- [x] Exception and error handling
- [x] Retry - run `.execute()` again
- [x] Convert to a data frame
- [x] Pivot table by selected reference data as rows and columns
- [x] Intra-day timestamp conversion and formatting
- [x] Export as CSV, Excel, Parquet etc (inherited from Panads)

### Dataset-specific Methods
- [x] FX ECN Volumes (daily and intra-day)
- [ ] Equity Index Volatility Surfaces
- [ ] FXO Calendar Weights


## License

Distributed under the Apache Software License 2.0. See `LICENSE` for more information.


## Contacts

If you have any question, please refer to `frequently asked page` in the documentation.

For more information about DataQuery, please visit [https://www.jpmorgan.com/markets/dataquery](https://www.jpmorgan.com/markets/dataquery).

For DataQuery API Specifications, please visit [https://developer.jpmorgan.com/products/dataquery_api/specification](https://developer.jpmorgan.com/products/dataquery_api/specification).

To contact us, please email [DataQuery_PyDataQuery@jpmorgan.com](mailto:DataQuery_PyDataQuery@jpmorgan.com).