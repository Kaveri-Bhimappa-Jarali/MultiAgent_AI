import uuid

import httpx
import pytest

from app.docker_lab_portal import create_portal


@pytest.mark.asyncio
async def test_portal_restricts_roles_origins_and_operation_ids(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "lab.html").write_text("<main>Lab view</main>")
    keys = {"attacker": "a" * 40, "victim": "v" * 40}
    portal = create_portal(tmp_path, "192.0.2.9", keys, "c" * 40)
    transport = httpx.ASGITransport(app=portal)
    async with httpx.AsyncClient(transport=transport, base_url="http://192.0.2.9:5180") as client:
        assert (await client.get("/lab/victim")).status_code == 401
        assert (await client.get("/lab/victim", auth=("attacker", keys["attacker"]))).status_code == 401
        assert (await client.get("/lab/victim", auth=("victim", keys["victim"]))).status_code == 200
        assert (await client.get("/api/events", auth=("victim", keys["victim"]))).status_code == 404
        assert (await client.get("/lab/victim", headers={"Host": "untrusted.invalid"})).status_code == 400

        endpoint = "/lab/attacker/api/transfer/"
        headers = {"Origin": str(client.base_url).rstrip("/"), "X-Lab-Request": str(uuid.uuid4())}
        assert (await client.post(endpoint + "public", headers=headers, auth=("victim", keys["victim"]))).status_code == 401
        assert (await client.post(endpoint + "public", headers={**headers, "Origin": "http://untrusted.invalid"},
                                  auth=("attacker", keys["attacker"]))).status_code == 403
        assert (await client.post(endpoint + "unknown", headers=headers,
                                  auth=("attacker", keys["attacker"]))).status_code == 404
