"""Small deterministic tests of financial calculations and failure cases."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from src.data import clean_monthly_returns, validate_monthly_returns, check_column_order, load_monthly_table
from src.models import run_regressions, estimate_hac_inference, market_beta_null_tests

ROOT=Path(__file__).resolve().parents[1]

def notebook_cell(filename, contains):
    nb=json.loads((ROOT/'notebooks'/filename).read_text(encoding='utf-8'))
    return next(''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code' and contains in ''.join(c['source']))

def test_cleaning_missing_codes_and_calendar():
    raw=pd.DataFrame({'x':['1.5','-99.99','-999']},index=[202001,202002,202003])
    clean=clean_monthly_returns(raw)
    assert clean.index.tolist()==list(pd.to_datetime(['2020-01-31','2020-02-29','2020-03-31']))
    assert clean.iloc[0,0]==.015 and clean.iloc[1:,0].isna().all()
    assert raw.iloc[1,0]=='-99.99'
    with pytest.raises(ValueError,match='Numeric conversion failed'):
        clean_monthly_returns(pd.DataFrame({'x':['bad']},index=[202001]))

def test_missing_duplicate_and_order_are_distinct():
    x=pd.DataFrame({'x':[1.,2.,3.]},index=pd.to_datetime(['2020-03-31','2020-01-31','2020-01-31']))
    report=validate_monthly_returns(x)
    assert list(report['missing_months'])==[pd.Timestamp('2020-02-29')]
    assert list(report['duplicate_months'])==[pd.Timestamp('2020-01-31')]
    assert not report['chronological']
    with pytest.raises(ValueError): check_column_order(pd.DataFrame(columns=['b','a']),['a','b'],'test')

def test_parser_selects_monthly_value_weighted_table(tmp_path):
    p=tmp_path/'sample.csv'
    p.write_text('header\nAverage Value Weighted Returns -- Monthly\n,x\n202001,2.0\n\nAverage Equal Weighted Returns -- Monthly\n,x\n202001,99\n')
    assert load_monthly_table(p,'Average Value Weighted Returns -- Monthly').iloc[0,0]==2

def test_actual_notebook_factor_construction_and_null_propagation():
    cols=[f'ME{s} BM{v}' for s in [1,2] for v in [1,2,3]]
    six=pd.DataFrame([[.01,.02,.06,.00,.01,.02],[np.nan,.02,.06,.00,.01,.02]],columns=cols)
    source=notebook_cell('02_factor_construction.ipynb','# Reconstruct factors').split('# Compare by date')[0]
    env={'pd':pd,'six_portfolios':six}; exec(source,env)
    actual=env['reconstructed_factors']
    np.testing.assert_allclose(actual.iloc[0],[.02,.035])
    assert actual.iloc[1].isna().all()

def test_actual_notebook_rf_subtraction_aligns_dates():
    dates=pd.to_datetime(['2020-01-31','2020-02-29'])
    cols=[f'ME{s} BM{v}' for s in range(1,6) for v in range(1,6)]
    combined=pd.DataFrame(.02,index=dates,columns=['twenty_five__'+c for c in cols])
    env={'pd':pd,'combined':combined,'factors':pd.DataFrame({'RF':[.005,.001]},index=dates[::-1]),'display':lambda *_:None}
    source=notebook_cell('02_factor_construction.ipynb','test_portfolios = combined')
    with pytest.raises(ValueError,match='indices must match'): exec(source,env)
    env['factors']=env['factors'].reindex(dates); exec(source,env)
    np.testing.assert_allclose(env['excess_returns'].iloc[:,0],[.019,.015])

@pytest.fixture
def synthetic():
    rng=np.random.default_rng(7); dates=pd.date_range('2000-01-31',periods=125,freq=pd.offsets.MonthEnd())
    f=pd.DataFrame(rng.normal(0,.03,(125,3)),index=dates,columns=['Mkt-RF','SMB','HML'])
    X=sm.add_constant(f).to_numpy(); noise=rng.normal(0,.01,125)
    noise-=X@np.linalg.lstsq(X,noise,rcond=None)[0]
    y=pd.DataFrame({'ME1 BM1':X@np.array([.002,1.2,.4,-.3])+noise},index=dates)
    return y,f

def test_known_coefficients_both_nulls_and_hac(synthetic):
    y,f=synthetic; run=run_regressions(y.index[0],y.index[-1],list(f),excess=y,factors=f)
    row=run['results'].iloc[0]
    np.testing.assert_allclose(row[['alpha','market_beta','smb_beta','hml_beta']],[.002,1.2,.4,-.3],atol=1e-12)
    robust,_=estimate_hac_inference(run['models'])
    tests=market_beta_null_tests(run['models'],robust)
    np.testing.assert_allclose(tests.t_statistic,(tests.market_beta-tests['null'])/tests.standard_error)
    assert set(tests['null'])=={0,1} and set(tests.covariance)=={'OLS','HAC'}
    np.testing.assert_allclose(run['fitted']+run['residuals'],y,atol=1e-12)

def test_missing_dates_and_collinear_factors_rejected(synthetic):
    y,f=synthetic
    damaged=y.copy(); damaged.iloc[4]=np.nan
    run=run_regressions(y.index[0],y.index[-1],['Mkt-RF'],excess=damaged,factors=f)
    assert list(run['excluded_dates'])==[y.index[4]]
    with pytest.raises(ValueError,match='consecutive'): estimate_hac_inference(run['models'])
    f['SMB']=f['Mkt-RF']
    with pytest.raises(ValueError,match='collinear'):
        run_regressions(y.index[0],y.index[-1],['Mkt-RF','SMB'],excess=y,factors=f)

def test_rolling_120_month_boundaries_and_no_future_data(synthetic):
    y,f=synthetic
    # Exercise actual regression selector over first and last 120-month windows.
    for left in [0,5]:
        run=run_regressions(y.index[left],y.index[left+119],['Mkt-RF'],excess=y,factors=f)
        assert run['data'].index.equals(y.index[left:left+120])
        altered=y.copy(); altered.loc[altered.index>y.index[left+119]]=1000
        again=run_regressions(y.index[left],y.index[left+119],['Mkt-RF'],excess=altered,factors=f)
        pd.testing.assert_frame_equal(run['results'],again['results'])
