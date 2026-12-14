from pathlib import Path
from types import SimpleNamespace

from jinja2 import Environment, FileSystemLoader, select_autoescape


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "app" / "templates"


def test_account_settings_collapsed_and_existing_controls_retained():
    source = (TEMPLATES / "portal_dashboard.html").read_text()
    fold = source.split('<details class="portal-settings-fold">', 1)[1]
    for control in ('/portal/security', '/portal/password', '/portal/notifications/preferences', 'id="push-enable"'):
        assert control in fold
    assert 'portal-account-hero' in source.split('<details class="portal-settings-fold">', 1)[0]


def test_watch_history_scroll_contains_results_not_pagination():
    source = (TEMPLATES / "portal_activity.html").read_text()
    assert source.index('portal-watch-filters') < source.index('portal-watch-scroll')
    assert source.index('portal-watch-scroll') < source.index('for item in watch_history') < source.index('portal-watch-pagination')
    assert 'aria-label="Watch history results" tabindex="0"' in source


def test_news_macro_renders_all_severities_and_keeps_auto_expansion_scope():
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape())
    macro = env.get_template("_portal_navigation.html").module.portal_topbar
    customer = SimpleNamespace(id=7)
    for severity in ("info", "advisory", "warning", "critical"):
        banner = SimpleNamespace(id=12, severity=severity, title="<script>alert(1)</script>", body="Service update")
        for account in (True, False):
            rendered = macro(customer, banner, account)
            assert 'id="portal-news-toggle"' in rendered
            assert 'data-news-id="12"' in rendered
            assert '&lt;script&gt;alert(1)&lt;/script&gt;' in rendered
            slot = rendered.split('id="portal-news-slot"', 1)[1].split('>', 1)[0]
            assert (" hidden" not in slot) == (account or severity == "critical")
    assert 'No active announcements' in macro(customer, None, False)
