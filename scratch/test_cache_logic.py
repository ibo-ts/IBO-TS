# Test computing performance and timing each block
import sys, os, time
os.environ['AUTH_SECRET_KEY'] = 'test'*16
os.environ['VAULT_MASTER_KEY'] = 'test'*16
sys.path.insert(0, 'backend')

from api.routes.signals_routes import _scanner_analytics, _compute_portfolio_performance_cached
# let's see how fast _compute_portfolio_performance would run

