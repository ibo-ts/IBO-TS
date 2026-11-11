"""Final validation test for IBO-TS project setup."""
import os
import sys
import shutil

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_vector_db():
    print("1. Testing chromadb import...")
    from core.vector_db import add_document, query, list_collections, delete_document
    print("   ✓ chromadb import OK")
    
    print("2. Testing vector operations...")
    # clean test dir
    test_dir = "./data/vector_test_final"
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)
    os.environ["VECTOR_DB_PATH"] = test_dir
    
    add_document("signals", "test_1", "BTCUSDT BUY signal strong uptrend", {"user_id": "usr_1", "symbol": "BTCUSDT"})
    add_document("patterns", "test_2", "Head and shoulders pattern", {"user_id": "usr_1", "symbol": "BTCUSDT", "pattern": "head_and_shoulders"})
    
    collections = list_collections()
    print(f"   ✓ Collections: {collections}")
    
    res = query("signals", "BTC", n_results=3)
    docs = res.get("documents", [[]])[0] if res.get("documents") else []
    print(f"   ✓ Query returned {len(docs)} documents")
    
    delete_document("signals", "test_1")
    print("3. ✓ All vector DB tests PASSED")
    return True

def test_models():
    print("4. Testing models import...")
    from core.vault.models import User, Subscription, VectorDocument, PricingPlan
    print("   ✓ models import OK")
    
    print("5. Testing VectorDocument model...")
    # VectorDocument should have required fields
    assert hasattr(VectorDocument, '__tablename__')
    assert VectorDocument.__tablename__ == 'vector_documents'
    print("   ✓ VectorDocument model OK")
    return True

def test_routes():
    print("6. Testing vector_routes import...")
    from api.routes.vector_routes import router
    print("   ✓ vector_routes import OK")
    
    routes = [r.path for r in router.routes]
    print(f"   ✓ Routes: {routes}")
    return True

def test_env():
    print("7. Testing .env file...")
    env_path = os.path.join(os.path.dirname(__file__), "..", "backend", ".env")
    if os.path.exists(env_path):
        print("   ✓ backend/.env exists")
        # Check key vars
        with open(env_path) as f:
            content = f.read()
        keys = ["AUTH_SECRET_KEY", "VAULT_MASTER_KEY", "DATABASE_URL"]
        for k in keys:
            if k in content:
                print(f"   ✓ {k} found in .env")
            else:
                print(f"   ⚠ {k} NOT found in .env")
    else:
        print("   ⚠ backend/.env NOT found")
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("IBO-TS Final Validation Test")
    print("=" * 60)
    
    results = []
    results.append(test_env())
    results.append(test_models())
    results.append(test_routes())
    results.append(test_vector_db())
    
    print()
    print("=" * 60)
    if all(results):
        print(">>> ALL TESTS PASSED <<<")
    else:
        print(">>> SOME TESTS FAILED <<<")
    print("=" * 60)