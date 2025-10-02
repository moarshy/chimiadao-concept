#!/usr/bin/env python3
"""
Example Python client for the Molecular ADT Service
Demonstrates integration between the Haskell service and Python backend
"""

import requests
import json
import time
from typing import Dict, Any, Optional

# Service configuration
SERVICE_URL = "http://localhost:3002"
TIMEOUT = 10  # seconds

class MolADTClient:
    """Python client for the Molecular ADT Service"""

    def __init__(self, base_url: str = SERVICE_URL):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'ChimiaDAO-Python-Client/1.0'
        })

    def health_check(self) -> Dict[str, Any]:
        """Check if the service is healthy"""
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "status": "unhealthy"}

    def get_sample_molecules(self) -> Dict[str, Any]:
        """Get list of available sample molecules"""
        try:
            response = self.session.get(f"{self.base_url}/samples", timeout=TIMEOUT)
            response.raise_for_status()
            return {"molecules": response.json(), "success": True}
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "success": False}

    def get_sample_molecule(self, molecule_name: str) -> Dict[str, Any]:
        """Get specific sample molecule by name"""
        try:
            response = self.session.get(
                f"{self.base_url}/samples/{molecule_name}",
                timeout=TIMEOUT
            )
            response.raise_for_status()
            return {"molecule": response.json(), "success": True}
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "success": False}

    def validate_molecule(
        self,
        sdf_content: Optional[str] = None,
        smiles: Optional[str] = None,
        include_properties: bool = True,
        validate_structure: bool = True
    ) -> Dict[str, Any]:
        """Validate molecular structure"""
        request_data = {
            "sdfContent": sdf_content,
            "smiles": smiles,
            "options": {
                "includeProperties": include_properties,
                "validateStructure": validate_structure,
                "calculateDescriptors": True
            }
        }

        try:
            response = self.session.post(
                f"{self.base_url}/validate",
                json=request_data,
                timeout=TIMEOUT
            )
            response.raise_for_status()
            return {"result": response.json(), "success": True}
        except requests.exceptions.RequestException as e:
            return {"error": str(e), "success": False}

def test_service():
    """Test the Molecular ADT Service endpoints"""
    client = MolADTClient()

    print("🧪 Testing Molecular ADT Service")
    print("=" * 50)

    # Test 1: Health check
    print("\n1️⃣ Health Check")
    health = client.health_check()
    if "status" in health:
        print(f"   Status: {health['status']}")
        print(f"   Version: {health.get('version', 'unknown')}")
        print(f"   Timestamp: {health.get('timestamp', 'unknown')}")
    else:
        print(f"   Error: {health.get('error', 'Unknown error')}")
        print("   ❌ Service may not be running. Start with: cabal run mol-adt-service")
        return False

    # Test 2: Sample molecules
    print("\n2️⃣ Sample Molecules")
    samples = client.get_sample_molecules()
    if samples["success"]:
        print(f"   Found {len(samples['molecules'])} sample molecules:")
        for mol in samples['molecules']:
            print(f"   - {mol['moleculeId']}: {mol['atomCount']} atoms, {mol['bondCount']} bonds")
    else:
        print(f"   Error: {samples['error']}")

    # Test 3: Specific sample molecule
    print("\n3️⃣ Water Molecule")
    water = client.get_sample_molecule("water")
    if water["success"]:
        mol = water["molecule"]
        print(f"   Molecule ID: {mol['moleculeId']}")
        print(f"   Atoms: {mol['atomCount']}")
        print(f"   Bonds: {mol['bondCount']}")
    else:
        print(f"   Error: {water['error']}")

    # Test 4: Validate known molecule
    print("\n4️⃣ Molecule Validation - Known Molecule")
    validation = client.validate_molecule(smiles="water")
    if validation["success"]:
        result = validation["result"]
        print(f"   Valid: {result['isValid']}")
        if result["properties"]:
            props = result["properties"]
            print(f"   Molecular Weight: {props.get('molecularWeight', 'N/A')}")
            print(f"   LogP: {props.get('logP', 'N/A')}")
            print(f"   Heavy Atoms: {props.get('heavyAtomCount', 'N/A')}")
        print(f"   Errors: {len(result.get('errors', []))}")
        print(f"   Warnings: {len(result.get('warnings', []))}")
    else:
        print(f"   Error: {validation['error']}")

    # Test 5: Validate unknown SMILES (should fail gracefully)
    print("\n5️⃣ Molecule Validation - Unknown SMILES")
    unknown_validation = client.validate_molecule(smiles="CCO")  # Ethanol SMILES
    if unknown_validation["success"]:
        result = unknown_validation["result"]
        print(f"   Valid: {result['isValid']}")
        if result['errors']:
            print(f"   Expected error: {result['errors'][0]['errorCode']}")
    else:
        print(f"   Error: {unknown_validation['error']}")

    # Test 6: Empty validation (should fail)
    print("\n6️⃣ Empty Validation Request")
    empty_validation = client.validate_molecule()
    if empty_validation["success"]:
        result = empty_validation["result"]
        print(f"   Valid: {result['isValid']}")
        if result['errors']:
            print(f"   Expected error: {result['errors'][0]['errorCode']}")
    else:
        print(f"   Error: {empty_validation['error']}")

    print("\n✅ All tests completed!")
    return True

def performance_test():
    """Simple performance test"""
    client = MolADTClient()

    print("\n⚡ Performance Test")
    print("=" * 30)

    molecules = ["water", "methane", "hydrogen", "benzene"]
    total_time = 0
    successful_requests = 0

    for molecule in molecules:
        start_time = time.time()
        result = client.validate_molecule(smiles=molecule)
        end_time = time.time()

        request_time = (end_time - start_time) * 1000  # Convert to milliseconds
        total_time += request_time

        if result["success"] and result["result"]["isValid"]:
            successful_requests += 1
            print(f"   {molecule}: {request_time:.1f}ms ✅")
        else:
            print(f"   {molecule}: {request_time:.1f}ms ❌")

    avg_time = total_time / len(molecules)
    print(f"\n   Average response time: {avg_time:.1f}ms")
    print(f"   Successful requests: {successful_requests}/{len(molecules)}")

    # Check if performance meets requirements (<200ms)
    if avg_time < 200:
        print(f"   Performance: ✅ Meets <200ms requirement")
    else:
        print(f"   Performance: ⚠️ Exceeds 200ms target")

if __name__ == "__main__":
    try:
        success = test_service()
        if success:
            performance_test()

        print(f"\n🎯 Next steps:")
        print(f"   1. Start the service: cd packages/mol-adt && cabal run mol-adt-service")
        print(f"   2. Test with Python backend: python examples/test_api.py")
        print(f"   3. Integrate with FastAPI using the examples in README.md")
        print(f"   4. Connect to Next.js frontend for molecular drawing")

    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()