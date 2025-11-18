from market_funcs import *

data = get_all_bonds('liquidity >: 35 and (complexities.id : 0 or complexities.id : 1 or complexities.id : 2)')
flt = "bond.currency:'RUB' and priceReturn>:24.03 and creditRating>:7 and liquidity>:40"
data = get_all_bonds(flt)

data_cur = [data.query('currency == "' + cur + '"')
    for cur in set(data['currency'])]

data_clear = pd.concat(
    [data_curs.reset_index(drop = True).apply(
            lambda x: clear_outliers(x)
            if x.name in ['priceReturn', 'currentYield', 'couponRate']
            else x,
            axis = 0)
        for data_curs in data_cur
    ]
)

data_filtered = data_clear.copy().dropna()

##################################

db = get_final_clusters(data_filtered)
