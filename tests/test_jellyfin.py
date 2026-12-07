from unittest.mock import patch
import httpx
import pytest
from app.integrations.jellyfin import JellyfinIntegration, JellyfinError


def test_discover_users_read_only():
    calls = []
    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return httpx.Response(200, json=[
            {"Id": "abc", "Name": "Tester", "Policy": {"IsAdministrator": False, "IsDisabled": True}},
            {"Id": "def", "Name": "Admin", "Policy": {"IsAdministrator": True}},
        ], request=httpx.Request("GET", url))
    with patch("app.integrations.jellyfin.httpx.get", side_effect=fake_get):
        result = JellyfinIntegration("http://jellyfin:8096", "secret").users()
    assert len(result) == 2
    assert result[0] == {"id": "abc", "name": "Tester", "admin": False, "disabled": True}
    assert result[1]["admin"]
    assert calls[0][0] == "http://jellyfin:8096/Users"
    assert calls[0][1]["headers"] == {"Authorization": 'MediaBrowser Token="secret"', "Accept": "application/json"}
    assert calls[0][1]["follow_redirects"] is False


def test_invalid_server_and_payload():
    with pytest.raises(JellyfinError):
        JellyfinIntegration("not a url", "secret")
    with pytest.raises(JellyfinError):
        JellyfinIntegration("http://localhost:8096", "")
    with patch("app.integrations.jellyfin.httpx.get", return_value=httpx.Response(200, json={"Users": []}, request=httpx.Request("GET", "http://test/Users"))):
        with pytest.raises(JellyfinError, match="Unexpected"):
            JellyfinIntegration("http://test", "x").users()


def test_create_user_posts_password_and_returns_identity():
    def fake_post(url, **kwargs):
        assert url == "http://jellyfin:8096/Users/New"
        assert kwargs["headers"]["Authorization"] == 'MediaBrowser Token="secret"'
        assert kwargs["json"] == {"Name": "customer1", "Password": "Changeme!"}
        return httpx.Response(200, json={"Id": "abc-123", "Name": "customer1"}, request=httpx.Request("POST", url))
    with patch("app.integrations.jellyfin.httpx.post", side_effect=fake_post):
        user = JellyfinIntegration("http://jellyfin:8096", "secret").create_user("customer1", "Changeme!")
    assert user == {"id": "abc-123", "name": "customer1"}


def test_create_user_rejection_does_not_leak_password():
    url = "http://jellyfin:8096/Users/New"
    response = httpx.Response(409, text='{"error":"conflict"}', request=httpx.Request("POST", url))
    with patch("app.integrations.jellyfin.httpx.post", return_value=response):
        with pytest.raises(JellyfinError) as exc:
            JellyfinIntegration("http://jellyfin:8096", "secret").create_user("taken", "Changeme!")
    assert "Changeme!" not in str(exc.value)
    assert "409" in str(exc.value)


def test_library_listing_from_virtual_folders():
    url = 'http://jf:8096/Library/VirtualFolders'
    response = httpx.Response(200, json=[{'ItemId':'one','Name':'Movies','CollectionType':'movies'}, {'ItemId':'two','Name':'TV'}], request=httpx.Request('GET',url))
    with patch('app.integrations.jellyfin.httpx.get',return_value=response):
        assert JellyfinIntegration('http://jf:8096','secret').libraries() == [
            {'id':'one','name':'Movies','type':'movies'}, {'id':'two','name':'TV','type':'mixed'}]


def test_library_update_preserves_other_permissions_and_verifies():
    url = 'http://jf:8096/Users/abc'
    state = {'EnableAllFolders': True, 'EnabledFolders':[], 'EnableMediaPlayback':True, 'MaxActiveSessions':4, 'IsAdministrator':False}
    def get(url,**kwargs):
        assert url == 'http://jf:8096/Users/abc'
        return httpx.Response(200,json={'Policy': dict(state)},request=httpx.Request('GET',url))
    def post(url,**kwargs):
        assert url == 'http://jf:8096/Users/abc/Policy'
        assert kwargs['json']['EnableMediaPlayback'] is True
        assert kwargs['json']['MaxActiveSessions'] == 4
        state.update(kwargs['json'])
        return httpx.Response(204,request=httpx.Request('POST',url))
    with patch('app.integrations.jellyfin.httpx.get',side_effect=get), patch('app.integrations.jellyfin.httpx.post',side_effect=post) as post_mock:
        client=JellyfinIntegration('http://jf:8096','secret')
        assert client.apply_libraries('abc',['two','one','one']) == {'state':'applied','libraries':['one','two']}
        assert client.apply_libraries('abc',['one','two']) == {'state':'unchanged','libraries':['one','two']}
        assert post_mock.call_count == 1


def test_library_update_never_modifies_admin():
    url='http://jf:8096/Users/abc'
    response=httpx.Response(200,json={'Policy':{'IsAdministrator':True,'EnableAllFolders':True}},request=httpx.Request('GET',url))
    with patch('app.integrations.jellyfin.httpx.get',return_value=response), patch('app.integrations.jellyfin.httpx.post') as post:
        assert JellyfinIntegration('http://jf:8096','x').apply_libraries('abc',[])['state']=='skipped_admin'
        post.assert_not_called()


def test_library_update_fails_closed_on_missing_policy():
    url='http://jf:8096/Users/abc'
    response=httpx.Response(200,json={'Id':'abc'},request=httpx.Request('GET',url))
    with patch('app.integrations.jellyfin.httpx.get',return_value=response), patch('app.integrations.jellyfin.httpx.post') as post:
        with pytest.raises(JellyfinError,match='complete user policy'):
            JellyfinIntegration('http://jf:8096','x').apply_libraries('abc',['one'])
        post.assert_not_called()


def test_unlinked_enforcement_uses_live_ids_and_preserves_all_links():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.db import Base
    from app.models import Integration, Customer, JellyfinAccount, AuditLog
    from app.services.jellyfin import reconcile_unlinked

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        integration = Integration(kind="jellyfin", name="Jellyfin", base_url="http://jf:8096", secret="secret")
        other = Integration(kind="jellyfin", name="Other")
        customer = Customer(name="Linked", exempt=True)
        db.add_all([integration, other, customer])
        db.flush()
        db.add_all([
            JellyfinAccount(integration_id=integration.id, jellyfin_user_id="linked", username="Linked", customer_id=customer.id),
            JellyfinAccount(integration_id=integration.id, jellyfin_user_id="old", username="Old"),
            JellyfinAccount(integration_id=other.id, jellyfin_user_id="new", username="Other server"),
        ])
        db.commit()
        users = [{"id": key, "name": key, "admin": key == "admin"} for key in
                 ["linked", "old", "new", "admin", "promoted", "failed", "restricted"]]
        outcomes = {"old": {"state": "applied"}, "new": {"state": "applied"},
                    "promoted": {"state": "skipped_admin"}, "restricted": {"state": "unchanged"}}
        def apply(user_id, libraries):
            assert libraries == []
            if user_id == "failed":
                raise JellyfinError("failed")
            return outcomes[user_id]
        with patch("app.services.jellyfin.JellyfinIntegration") as client:
            client.return_value.users.return_value = users
            client.return_value.apply_libraries.side_effect = apply
            assert reconcile_unlinked(db, integration) == {
                "applied": 2, "unchanged": 1, "linked": 1, "skipped_admin": 2, "failed": 1}
            assert [call.args[0] for call in client.return_value.apply_libraries.call_args_list] == [
                "old", "new", "promoted", "failed", "restricted"]
        assert db.query(AuditLog).filter_by(action="jellyfin.unlinked.revoke").count() == 2
        assert db.query(AuditLog).filter_by(action="jellyfin.unlinked.error").count() == 1
        assert db.query(JellyfinAccount).count() == 3
        assert not integration.jellyfin_enforce_unlinked

        with patch("app.services.jellyfin.JellyfinIntegration") as client:
            client.return_value.users.side_effect = JellyfinError("discovery failed")
            with pytest.raises(JellyfinError):
                reconcile_unlinked(db, integration)
            client.return_value.apply_libraries.assert_not_called()


def test_library_update_refuses_unknown_administrator_status():
    url = "http://jf:8096/Users/abc"
    response = httpx.Response(200, json={"Policy": {"EnableAllFolders": True}}, request=httpx.Request("GET", url))
    with patch("app.integrations.jellyfin.httpx.get", return_value=response), patch("app.integrations.jellyfin.httpx.post") as post:
        with pytest.raises(JellyfinError, match="administrator status"):
            JellyfinIntegration("http://jf:8096", "x").apply_libraries("abc", [])
        post.assert_not_called()


def test_provision_customer_only_eligible_and_unique_password(monkeypatch):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.db import Base
    from app.models import Integration, Customer, JellyfinAccount, Package, PackageEntitlement, BillingTier, Subscription
    from app.services import jellyfin
    monkeypatch.setattr(jellyfin.settings, "app_secret", "test-persistent-secret")
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        integration = Integration(kind="jellyfin", name="Jellyfin", base_url="http://jf:8096", secret="x", jellyfin_auto_provision=True)
        package = Package(name="Media")
        tier = BillingTier(package=package, name="Monthly", price=10, interval_unit="month", interval_count=1)
        customer = Customer(name="Eligible", plex_username="eligible", status="active")
        suspended = Customer(name="Suspended", status="suspended")
        db.add_all([integration, package, tier, customer, suspended])
        db.flush()
        db.add_all([PackageEntitlement(package_id=package.id, integration_id=integration.id, resource_type="library", resource_id="movies", resource_name="Movies"),
                    Subscription(customer_id=customer.id, billing_tier_id=tier.id, status="active"),
                    Subscription(customer_id=suspended.id, billing_tier_id=tier.id, status="suspended")])
        db.commit()
        with patch("app.services.jellyfin.JellyfinIntegration") as factory:
            client = factory.return_value
            client.users.return_value = [{"id":"other", "name":"eligible"}]
            assert jellyfin.provision_customer(db, customer, integration) == "conflict"
            assert jellyfin.provision_customer(db, suspended, integration) == "ineligible"
            client.create_user.assert_not_called()
            client.users.return_value = []
            client.create_user.return_value = {"id":"new", "name":"eligible"}
            client.apply_libraries.return_value = {"state":"applied"}
            assert jellyfin.provision_customer(db, customer, integration) == "created"
            account = db.query(JellyfinAccount).one()
            password = client.create_user.call_args.args[1]
            assert password != "Changeme!" and len(password) >= 24
            assert jellyfin.reveal_initial_password(account) == password
            assert password not in account.initial_password_encrypted
            assert not account.provisioning_pending
            client.apply_libraries.assert_called_once_with("new", ["movies"])
            assert jellyfin.provision_customer(db, customer, integration) == "linked"
            client.create_user.assert_called_once()
