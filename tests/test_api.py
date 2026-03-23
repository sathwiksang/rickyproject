"""
SonicLens — API Endpoint Tests

Validates REST API behavior including CRUD operations, pagination,
filtering, and error handling.
"""

from __future__ import annotations

import json


class TestHealthEndpoint:
    """Verify the health check route."""

    def test_health_returns_ok(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["status"] == "ok"
        assert data["app"] == "SonicLens"


class TestTracksAPI:
    """Track CRUD endpoint tests."""

    def test_list_tracks_empty(self, client):
        resp = client.get("/api/v1/tracks")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["data"] == []
        assert body["meta"]["total"] == 0

    def test_create_track_minimal(self, client):
        payload = {"title": "New Song", "artist_name": "New Artist"}
        resp = client.post(
            "/api/v1/tracks",
            data=json.dumps(payload),
            content_type="application/json",
        )
        assert resp.status_code == 201
        data = resp.get_json()["data"]
        assert data["title"] == "New Song"
        assert data["artist_name"] == "New Artist"

    def test_create_track_with_genres(self, client):
        payload = {
            "title": "Genre Track",
            "artist_name": "Genre Artist",
            "genre_names": ["Rock", "Blues"],
            "release_year": 2022,
        }
        resp = client.post(
            "/api/v1/tracks",
            data=json.dumps(payload),
            content_type="application/json",
        )
        assert resp.status_code == 201
        data = resp.get_json()["data"]
        assert set(data["genres"]) == {"Rock", "Blues"}

    def test_create_track_missing_title(self, client):
        resp = client.post(
            "/api/v1/tracks",
            data=json.dumps({"artist_name": "X"}),
            content_type="application/json",
        )
        assert resp.status_code == 400

    def test_get_track_not_found(self, client):
        resp = client.get("/api/v1/tracks/9999")
        assert resp.status_code == 404

    def test_delete_track(self, client):
        # Create then delete
        payload = {"title": "Delete Me", "artist_name": "Temp Artist"}
        create_resp = client.post(
            "/api/v1/tracks",
            data=json.dumps(payload),
            content_type="application/json",
        )
        track_id = create_resp.get_json()["data"]["id"]

        del_resp = client.delete(f"/api/v1/tracks/{track_id}")
        assert del_resp.status_code == 200

        get_resp = client.get(f"/api/v1/tracks/{track_id}")
        assert get_resp.status_code == 404

    def test_pagination(self, client):
        # Create 5 tracks
        for i in range(5):
            client.post(
                "/api/v1/tracks",
                data=json.dumps({"title": f"Track {i}", "artist_name": "Bulk Artist"}),
                content_type="application/json",
            )

        resp = client.get("/api/v1/tracks?page=1&per_page=2")
        body = resp.get_json()
        assert len(body["data"]) == 2
        assert body["meta"]["total"] == 5
        assert body["meta"]["total_pages"] == 3


class TestArtistsAPI:
    """Artist endpoint tests."""

    def test_list_artists_empty(self, client):
        resp = client.get("/api/v1/artists")
        assert resp.status_code == 200
        assert resp.get_json()["data"] == []

    def test_artist_created_via_track(self, client):
        client.post(
            "/api/v1/tracks",
            data=json.dumps({"title": "A", "artist_name": "Created Artist"}),
            content_type="application/json",
        )
        resp = client.get("/api/v1/artists")
        artists = resp.get_json()["data"]
        assert any(a["name"] == "Created Artist" for a in artists)


class TestDashboardAPI:
    """Dashboard aggregation endpoint tests."""

    def test_overview_empty(self, client):
        resp = client.get("/api/v1/dashboard/overview")
        assert resp.status_code == 200
        data = resp.get_json()["data"]
        assert data["total_tracks"] == 0

    def test_distributions_empty(self, client):
        resp = client.get("/api/v1/dashboard/distributions")
        assert resp.status_code == 200


class TestComparisonAPI:
    """Comparison endpoint validation tests."""

    def test_compare_tracks_requires_body(self, client):
        resp = client.post("/api/v1/compare/tracks")
        assert resp.status_code == 400

    def test_compare_tracks_requires_minimum(self, client):
        resp = client.post(
            "/api/v1/compare/tracks",
            data=json.dumps({"track_ids": [1]}),
            content_type="application/json",
        )
        assert resp.status_code == 400

    def test_compare_artists_requires_body(self, client):
        resp = client.post("/api/v1/compare/artists")
        assert resp.status_code == 400
