import json
import os
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any

THIRDFI_DIR = Path(__file__).parent.parent / "data" / "thirdfi"


class ThirdFiService:
    def __init__(self):
        self.contracts = self._load_contracts()
        self.funds = self._build_funds()

    def _load_contracts(self) -> Dict[str, Dict[str, Any]]:
        contracts = {}
        networks = ["avaxMainnet", "avaxTestnet", "auroraMainnet", "bscMainnet", "ethRinkeby", "maticMainnet"]
        for network in networks:
            deployments_dir = THIRDFI_DIR / "deployments" / network
            if not deployments_dir.exists():
                continue
            contracts[network] = {}
            for fname in os.listdir(str(deployments_dir)):
                if not fname.endswith(".json") or fname == "solcInputs" or fname.startswith("solcInputs"):
                    continue
                if "_Implementation" in fname or "_Proxy" in fname:
                    continue
                filepath = deployments_dir / fname
                try:
                    with open(filepath) as f:
                        data = json.load(f)
                    if "address" in data and "abi" in data:
                        name = fname.replace(".json", "")
                        contracts[network][name] = {
                            "address": data["address"],
                            "abi_count": len(data["abi"]),
                            "functions": [x["name"] for x in data["abi"] if x.get("type") == "function"],
                        }
                except (json.JSONDecodeError, KeyError):
                    pass
        return contracts

    def _build_funds(self) -> List[Dict[str, Any]]:
        FUNDS = [
            {
                "id": "mwi",
                "name": "Market Weighted Index",
                "ticker": "MWI",
                "description": "Tracks major crypto assets with market-cap weighting. A secure way to gain diversified exposure to Bitcoin, Ethereum, and top cryptocurrencies.",
                "network": "Avalanche",
                "chain_id": 43114,
                "vault_address": "0x5aCBd5b82edDae114EC0703c86d163bD0107367c",
                "strategy_address": "0x4BA2E2FbEb001b47A4C892B8dBe480B4151f2653",
                "token_address": "0x5aCBd5b82edDae114EC0703c86d163bD0107367c",
                "explorer_url": "https://snowtrace.io/address/0x5aCBd5b82edDae114EC0703c86d163bD0107367c",
                "risk_level": "Medium",
                "category": "Market-Cap Weighted",
                "management_fee": 0.015,
                "performance_fee": 0.0,
                "min_investment": 100,
                "assets": [
                    {"symbol": "WBTC", "name": "Wrapped Bitcoin", "target_perc": 0.25, "address": "0x50b7545627a5162F82A992c33b87aDc75187B218"},
                    {"symbol": "WETH", "name": "Wrapped Ether", "target_perc": 0.25, "address": "0x49D5c2BdFfac6CE2BFdB6640F4F80f226bc10bAB"},
                    {"symbol": "WAVAX", "name": "Wrapped AVAX", "target_perc": 0.25, "address": "0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7"},
                    {"symbol": "USDt", "name": "USD Tether", "target_perc": 0.25, "address": "0x9702230A8Ea53601f5cD2dc00fDBc13d4dF4A8c7"},
                ],
                "integrations": ["TraderJoe", "Aave V3", "cBridge"],
                "status": "active",
            },
            {
                "id": "bni",
                "name": "Blockchain Network Index",
                "ticker": "BNI",
                "description": "A tokenised crypto index fund tracking major Layer 1 Blockchain Network utility tokens. Get diversified exposure to the infrastructure layer of crypto.",
                "network": "Avalanche",
                "chain_id": 43114,
                "vault_address": "0xe76367024ca3AEeC875A03BB395f54D7c6A82eb0",
                "strategy_address": "0x4BA2E2FbEb001b47A4C892B8dBe480B4151f2653",
                "token_address": "0x52942c46F355aC354CFdeF72fd96b41eE10D7C72",
                "explorer_url": "https://snowtrace.io/address/0x52942c46F355aC354CFdeF72fd96b41eE10D7C72",
                "risk_level": "High",
                "category": "L1 Network Tokens",
                "management_fee": 0.02,
                "performance_fee": 0.1,
                "min_investment": 50,
                "assets": [
                    {"symbol": "WAVAX", "name": "Avalanche", "target_perc": 0.30, "address": "0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7"},
                    {"symbol": "WMATIC", "name": "Polygon", "target_perc": 0.25, "address": "0x7D1AfA7B718fb893dB30A3aBc0Cfc608AaCfeBB0"},
                    {"symbol": "WETH", "name": "Ethereum", "target_perc": 0.25, "address": "0x49D5c2BdFfac6CE2BFdB6640F4F80f226bc10bAB"},
                    {"symbol": "WBNB", "name": "BNB Chain", "target_perc": 0.20, "address": "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c"},
                ],
                "integrations": ["TraderJoe", "Aave V3", "cBridge", "Multichain"],
                "status": "active",
            },
            {
                "id": "lci",
                "name": "Low-risk Crypto Index",
                "ticker": "LCI",
                "description": "A low-risk tokenised crypto index fund tracking major stablecoins. Stable and consistent returns through yield farming strategies.",
                "network": "BSC",
                "chain_id": 56,
                "vault_address": "0x8FD52c2156a0475e35E0FEf37Fa396611062c9b6",
                "strategy_address": "",
                "token_address": "0x8FD52c2156a0475e35E0FEf37Fa396611062c9b6",
                "explorer_url": "https://bscscan.com/address/0x8FD52c2156a0475e35E0FEf37Fa396611062c9b6",
                "risk_level": "Low",
                "category": "Stablecoin Yield",
                "management_fee": 0.01,
                "performance_fee": 0.0,
                "min_investment": 10,
                "assets": [
                    {"symbol": "USDT", "name": "Tether", "target_perc": 0.34, "address": "0x55d398326f99059fF775485246999027B3197955"},
                    {"symbol": "USDC", "name": "USD Coin", "target_perc": 0.33, "address": "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d"},
                    {"symbol": "BUSD", "name": "Binance USD", "target_perc": 0.33, "address": "0xe9e7CEA3DedcA5984780Bafc599bD69ADd087D56"},
                ],
                "integrations": ["PancakeSwap", "Venus"],
                "status": "active",
            },
            {
                "id": "sti",
                "name": "Staking Index",
                "ticker": "STI",
                "description": "A tokenised index fund tracking major staked assets. Earn staking rewards across multiple proof-of-stake networks through a single token.",
                "network": "Multi-Chain",
                "chain_id": 0,
                "vault_address": "",
                "strategy_address": "",
                "token_address": "",
                "explorer_url": "",
                "risk_level": "Medium",
                "category": "Staked Assets",
                "management_fee": 0.015,
                "performance_fee": 0.1,
                "min_investment": 100,
                "assets": [
                    {"symbol": "stETH", "name": "Lido Staked ETH", "target_perc": 0.30, "address": "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84"},
                    {"symbol": "stMATIC", "name": "Staked MATIC", "target_perc": 0.25, "address": "0x9ee91F9f426fA633d227f7a9b000E28b9dfd8599"},
                    {"symbol": "stNEAR", "name": "Staked NEAR", "target_perc": 0.25, "address": "0x07F9F7f963C5cD2BBFFd30CcfB964Be114332E30"},
                    {"symbol": "aAVAXb", "name": "Aave Staked AVAX", "target_perc": 0.20, "address": "0x6C6f910A79639dcC94b4feEF59Ff507c2E843929"},
                ],
                "integrations": ["Lido", "Aave", "Meta Pool", "cBridge"],
                "status": "active",
            },
        ]

        random.seed(42)
        base_date = datetime(2024, 1, 1)
        for fund in FUNDS:
            fund["created_at"] = base_date.isoformat()
            fund["total_supply"] = self._gen_value(1_000_000, 10_000_000)
            fund["nav_per_token"] = self._gen_value(0.5, 3.0)
            fund["nav"] = fund["total_supply"] * fund["nav_per_token"]
            fund["apr"] = self._gen_value(0.04, 0.18)
            fund["apy"] = fund["apr"] * 1.02
            fund["holders"] = self._gen_value(500, 5000, int)
            fund["daily_volume"] = self._gen_value(10000, 500000)
        return FUNDS

    def _gen_value(self, lo: float, hi: float, typ: type = float) -> Any:
        v = lo + (hi - lo) * random.random()
        return typ(v) if typ == int else round(v, 4)

    def get_all_funds(self) -> List[Dict]:
        return self._attach_historical(self.funds)

    def get_fund(self, fund_id: str) -> Optional[Dict]:
        fund = next((f for f in self.funds if f["id"] == fund_id), None)
        if fund:
            return self._attach_single_history(fund)
        return None

    def get_networks(self) -> List[Dict]:
        seen = set()
        networks = []
        for name, contracts in self.contracts.items():
            display = name.replace("Mainnet", "").replace("Testnet", " (Testnet)").replace("ethRinkeby", "Ethereum (Rinkeby)")
            contract_count = len(contracts)
            if name not in seen:
                seen.add(name)
                networks.append({
                    "id": name,
                    "name": display,
                    "contract_count": contract_count,
                    "contracts": list(contracts.keys()),
                })
        return networks

    def get_contract_addresses(self) -> List[Dict]:
        addresses = []
        for network, contracts in self.contracts.items():
            for name, info in contracts.items():
                addresses.append({
                    "network": network,
                    "name": name,
                    "address": info["address"],
                    "functions": info["functions"],
                    "function_count": info["abi_count"],
                })
        return addresses

    def _attach_historical(self, funds: List[Dict]) -> List[Dict]:
        import copy
        result = []
        for fund in funds:
            f = copy.deepcopy(fund)
            f["historical_nav"] = self._gen_historical_nav(fund["id"])
            f["historical_tvl"] = self._gen_historical_tvl(fund["id"])
            result.append(f)
        return result

    def _attach_single_history(self, fund: Dict) -> Dict:
        import copy
        f = copy.deepcopy(fund)
        f["historical_nav"] = self._gen_historical_nav(fund["id"])
        f["historical_tvl"] = self._gen_historical_tvl(fund["id"])
        return f

    def _gen_historical_nav(self, fund_id: str) -> List[Dict]:
        random.seed(hash(fund_id) % 10000)
        days = 180
        data = []
        base_nav = 1.0
        val = base_nav
        for i in range(days, 0, -1):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            val *= 1 + random.gauss(0.001, 0.025)
            val = max(val, base_nav * 0.5)
            data.append({"date": date, "nav": round(val, 4)})
        return data

    def _gen_historical_tvl(self, fund_id: str) -> List[Dict]:
        random.seed(hash(fund_id + "_tvl") % 10000)
        days = 180
        data = []
        base_tvl = 2_000_000 + hash(fund_id) % 10_000_000
        val = float(base_tvl)
        for i in range(days, 0, -1):
            date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            val *= 1 + random.gauss(0.002, 0.03)
            val = max(val, base_tvl * 0.3)
            data.append({"date": date, "tvl": round(val, 2)})
        return data

    def get_composition(self, fund_id: str) -> Optional[List[Dict]]:
        fund = next((f for f in self.funds if f["id"] == fund_id), None)
        if not fund:
            return None
        random.seed(hash(fund_id + "_comp") % 10000)
        assets = fund["assets"]
        total = sum(a["target_perc"] for a in assets)
        current = []
        for a in assets:
            drift = random.uniform(-0.03, 0.03)
            perc = max(0.01, a["target_perc"] / total + drift)
            current.append({
                "symbol": a["symbol"],
                "name": a["name"],
                "address": a["address"],
                "target_percentage": round(a["target_perc"] / total * 100, 1),
                "current_percentage": round(perc * 100, 1),
                "balance": round(self._gen_value(10000, 500000), 2),
                "price": round(self._gen_value(1, 50000), 2),
            })
        total_current = sum(c["current_percentage"] for c in current)
        for c in current:
            c["current_percentage"] = round(c["current_percentage"] / total_current * 100, 1)
        return current


thirdfi_service = ThirdFiService()
