"""Run with python test_app.py after setup.py."""
from streamlit.testing.v1 import AppTest
from pathlib import Path
app=AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=30).run()
assert not app.exception
app.button[0].click().run()
assert not app.exception and [m.value for m in app.metric]==['1','1','1']
app.button[1].click().run()
assert not app.exception and any('Contradicted' in m.value for m in app.markdown)
app.text_area[2].set_value('{"status":"safety"}')
app.button[1].click().run()
assert not app.exception and app.info
app.text_area[2].set_value('{"status":"answered","text":"Test","sources":[{"number":1,"text":"a"},{"number":1,"text":"b"}]}')
app.button[1].click().run()
assert not app.exception and 'Duplicate' in app.error[0].value
print('Dashboard, adapter, safety bypass and duplicate ID check passed.')
