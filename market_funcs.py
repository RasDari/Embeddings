import warnings
warnings.filterwarnings("ignore")

import requests
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans


def find_center(data, center):
    data = np.append(data, center)
    rng = np.ptp(data) * 0.2
    counter = 0
    while center != np.nanmean(data[(data >= center - rng) & (data <= center + rng)]):
        center = np.nanmean(data[(data >= center - rng) & (data <= center + rng)])
        counter += 1
        if counter > 10:
            break
    return center


def mean_geom(data):
    if (data < 0).any():
        res = np.exp(np.mean(np.log(1 + data)))
    else:
        res = np.exp(np.mean(np.log(data)))
    return res


def clear_outliers(data):
    data = data[data != 0]
    q1 = np.nanpercentile(data, 25)
    q3 = np.nanpercentile(data, 75)
    sigma = q3-q1
    #print(sigma, q1, q3)
    data[(data <= q1 - 1.5 * sigma) + (data >= q3 + 1.5 * sigma)] = np.nan

    return data


def find_clusters(data):
    kmeans = KMeans(n_clusters = 3,
                    init = 'k-means++',
                    max_iter = 300,
                    n_init = 10)
    clus = kmeans.fit_predict(np.column_stack(tuple([data, data])))
    cent = np.array([np.max(data[clus == i]) for i in range(3)])
    return clus, np.sort(cent[cent != np.max(cent)])


def get_all_bonds(flt):
    url = "https://test-api.dohod.local/analytics-management-service/bonds-integrator-service/bonds/flex"

    fields_out = ['nameShortHde', 'isin', 'price', 'currency', 'yearsToMaturity',
         'priceReturn', 'couponRate', 'currentYield', 'volMedian',
         'duration', 'bestScore', 'estimationRating', '']

    payload = {
        "filter": flt,
        "fields": ','.join(fields_out)
    }
    headers = {
        "accept": "*/*",
        "Content-Type": 'application/json'
    }
    params = {}

    n_bonds = requests.post(url,
                            json = payload,
                            headers = headers,
                            verify = False).json()['totalElements']

    result = pd.DataFrame()
    pages = []
    page = 0
    while len(result) < n_bonds:
        #print(len(result), n_bonds)
        params['page'] = page
        resp = requests.post(url,
                             json = payload,
                             headers = headers,
                             params=params,
                             verify = False)
        page += 1

        data = pd.DataFrame(
            resp.json()['content'])

        pages.append(data)
        result = pd.concat(pages)

    print(f'FOUND {result.shape[0]} BONDS')
    #return result
    try:
        return result.dropna(subset=['price', 'priceReturn']).sort_values('priceReturn')
    except:
        return result



def get_final_clusters(data_filtered):
    ##################################### SEPARATE CURRENCIES #############################################

    curs = [data_filtered.query('currency == "' + cur + '"') for cur in set(data_filtered['currency'])]

    ##################################### FINAL CLUSTERS #############################################

    clust_cols = ['couponRate', 'currentYield', 'volMedian']
    ytms = ['low1', '1to3', '3to5', '5to10', 'high10']
    all_clus = []
    for df in curs:
        dfs = [
            df.query('yearsToMaturity <= 1'),
            df.query('1 < yearsToMaturity <= 3'),
            df.query('3 < yearsToMaturity <= 5'),
            df.query('5 < yearsToMaturity <= 10'),
            df.query('yearsToMaturity > 10')
        ]
        print([i.shape for i in dfs])
        if df.shape[0] >= 3:
            new = df[clust_cols].apply(lambda x: find_clusters(x)[1]
            if x.name != 'volMedian'
            else find_clusters(clear_outliers(x).dropna())[1], axis = 0)
        ytm_clus = [pd.DataFrame(find_clusters(dat['priceReturn'])[1],
                                 columns = ['priceReturn' + '_' + ytms[ytm]])
                    if dat.shape[0] > 2
                    else None
                    for ytm, dat in enumerate(dfs)]
        if np.sum([cl is None for cl in ytm_clus]) == len(ytm_clus):
            ytm_clus = [pd.DataFrame(find_clusters(df['priceReturn'])[1],
                                 columns = ['priceReturn' + '_' + ytms[0]])
                        if df.shape[0] > 2
                        else None]
        res = pd.concat(ytm_clus + [new], axis = 1)
        res['currency'] = [df.currency.iloc[0]]*2
        res['border'] = ['R1', 'R2']
        all_clus.append(res)

    db = pd.concat(all_clus)
    db['priceReturn'] = np.mean(db[['priceReturn_low1', 'priceReturn_1to3', 'priceReturn_3to5',
           'priceReturn_5to10']], axis = 1)

    db = db[['priceReturn', 'priceReturn_low1', 'priceReturn_1to3', 'priceReturn_3to5',
           'priceReturn_5to10', 'couponRate', 'currentYield',
           'volMedian', 'currency', 'border']]

    db.iloc[:, :-2] = db.iloc[:, :-2].T.fillna(method='ffill').T
    return db


