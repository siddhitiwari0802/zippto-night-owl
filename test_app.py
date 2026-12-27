"""Smoke test in Streamlit's headless test runtime. Run python test_app.py."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from metrics import ask, load_cells

app = AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=45)

def check():
    app.run()
    assert not app.exception, app.exception

check()
assert app.dataframe[0].value.Orders.sum()==29343
for i,value in enumerate(['Hyderabad','Night',app.selectbox[2].options[-1],'Free delivery']):
    app.selectbox[i].select(value)
check()
assert app.dataframe[0].value.Orders.sum()>0
app.selectbox[4].select(app.selectbox[4].options[1])
check()
app.selectbox[5].select('01:00')
app.selectbox[6].select('Hour')
check()
assert len(app.dataframe[0].value)==1
app.selectbox[2].select('Before launch · W1–8')
check()
assert len(app.info)==1
app.selectbox[1].select('Day')
check()
assert app.dataframe[0].value.Orders.sum()>0
app.selectbox[2].select('Since launch · W9–16')
check()
for page in ['Economics','Experiment','Outlook','Ask the data','SQL answers','Overview']:
    app.radio[0].set_value(page)
    check()
    if page=='Ask the data':
        app.button[0].click()
        check()
        assert 'Hyderabad' in app.session_state.history[-1][1]
    if page=='SQL answers':
        assert len(app.code)==12
df = load_cells()
assert '85.72%' in ask(df,'night repeat rate')
assert '29,343' in ask(df,'number of night orders')
assert '316,981' in ask(df,'orders all 16 weeks')
print('Passed all six views, filters, store/hour drill-down, empty selection, chat and SQL checks.')
