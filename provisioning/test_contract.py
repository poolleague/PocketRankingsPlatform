"""Regression tests for the host's exact claim and private origin boundaries."""
import tempfile
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace

from contract import Claim, ProvisioningError, private_origin
from executor import Installation, atomic_file


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.config = SimpleNamespace(tournament_domain="tournament.provision.example.test", public_port=55460,
                                      image="sha256:" + "a" * 64, postgres="sha256:" + "b" * 64)
        self.data = dict(installation=str(uuid.uuid4()), slug="north-table", action="install",
                         origin="https://north-table.tournament.provision.example.test:55460",
                         imageId=self.config.image, lease="c" * 64)

    def test_accepts_exact_bound_claim(self):
        claim = Claim.parse(self.data, self.config)
        self.assertEqual(claim.installation, self.data["installation"])

    def test_refuses_path_domain_image_and_action_input(self):
        for key, value in [
            ("slug", "../outside"), ("slug", "north-table;other"),
            ("origin", "https://elsewhere.example.test:55460"), ("origin", self.data["origin"] + "/"),
            ("installation", "invalid"), ("imageId", "tournament:latest"), ("action", "delete"), ("lease", "short"),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises((ProvisioningError, ValueError)):
                Claim.parse(self.data | {key: value}, self.config)

    def test_restricts_private_gateway_origin(self):
        self.assertEqual(private_origin("https://private.provision.example.test:55461").port, 55461)
        for value in ("https://pocketrankings.com:55461", "http://private.provision.example.test:55461",
                      "https://user@private.provision.example.test:55461", "https://private.provision.example.test:55461/?x=y"):
            with self.subTest(value=value), self.assertRaises(ProvisioningError):
                private_origin(value)

    def test_installation_refuses_existing_unowned_path(self):
        with tempfile.TemporaryDirectory() as root:
            self.config.root = Path(root)
            claim = Claim.parse(self.data, self.config)
            installation = Installation(self.config, claim)
            installation.root.mkdir(parents=True)
            atomic_file(installation.root / "identity.json", '{"installation":"other"}')
            with self.assertRaises(ProvisioningError):
                installation.assert_identity()


if __name__ == "__main__":
    unittest.main()
