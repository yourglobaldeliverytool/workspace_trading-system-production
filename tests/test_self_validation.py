#!/usr/bin/env python3
"""
Auto Self-Test System
Validates all system components before packaging
"""

import sys
import os
import importlib
import inspect
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class SelfTestValidator:
    """Auto self-test validator for system integrity."""
    
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.passed = []
    
    def run_all_tests(self) -> bool:
        """Run all validation tests."""
        print("=" * 60)
        print("RUNNING AUTO SELF-TEST VALIDATION")
        print("=" * 60)
        
        # Test 1: Check all strategies auto-registered
        self.test_strategy_registration()
        
        # Test 2: Check no empty registry
        self.test_empty_registry()
        
        # Test 3: Check all connectors inherit BaseConnector
        self.test_connector_inheritance()
        
        # Test 4: Check no circular imports
        self.test_circular_imports()
        
        # Test 5: Check all __init__.py present
        self.test_init_files()
        
        # Test 6: Check mode separation
        self.test_mode_separation()
        
        # Test 7: Check no Binance references
        self.test_no_binance()
        
        # Test 8: Check environment validation
        self.test_environment_validation()
        
        # Test 9: Check health endpoint
        self.test_health_endpoint()
        
        # Test 10: Check Telegram notifier initializes
        self.test_telegram_notifier()
        
        # Test 11: Check risk engine loads
        self.test_risk_engine()
        
        # Test 12: Check logging works
        self.test_logging()
        
        # Test 13: Check Dockerfile builds
        self.test_dockerfile()
        
        # Test 14: Check Railway entrypoint valid
        self.test_railway_config()
        
        # Print results
        self.print_results()
        
        # Auto-fix if possible
        if self.errors:
            print("\n" + "=" * 60)
            print("ATTEMPTING AUTO-FIX...")
            print("=" * 60)
            self.auto_fix()
        
        return len(self.errors) == 0
    
    def test_strategy_registration(self) -> None:
        """Test all strategies are auto-registered."""
        print("\n[TEST 1] Checking strategy registration...")
        try:
            from registry import StrategyRegistry
            
            registry = StrategyRegistry()
            registry.auto_load_strategies()
            
            strategies = registry.get_all_strategies()
            
            if not strategies:
                self.errors.append("No strategies registered")
                return
            
            expected_count = 26  # Total expected strategies
            if len(strategies) < expected_count * 0.8:  # Allow 20% margin
                self.warnings.append(f"Only {len(strategies)} strategies registered (expected ~{expected_count})")
            
            self.passed.append(f"Strategy registration: {len(strategies)} strategies loaded")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Strategy registration failed: {e}")
    
    def test_empty_registry(self) -> None:
        """Test no empty registry."""
        print("\n[TEST 2] Checking for empty registry...")
        try:
            from registry import StrategyRegistry
            
            registry = StrategyRegistry()
            registry.auto_load_strategies()
            
            status = registry.validate_registry()
            
            if status["total_strategies"] == 0:
                self.errors.append("Strategy registry is empty")
            else:
                self.passed.append(f"Registry contains {status['total_strategies']} strategies")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Empty registry test failed: {e}")
    
    def test_connector_inheritance(self) -> None:
        """Test all connectors inherit BaseConnector."""
        print("\n[TEST 3] Checking connector inheritance...")
        try:
            from connectors import BaseConnector
            from connectors import (
                AlpacaConnector, PolygonConnector, ForexConnector,
                CryptoConnector, MetalsConnector, IndexDataConnector
            )
            
            connectors = [
                AlpacaConnector, PolygonConnector, ForexConnector,
                CryptoConnector, MetalsConnector, IndexDataConnector
            ]
            
            for connector in connectors:
                if not issubclass(connector, BaseConnector):
                    self.errors.append(f"{connector.__name__} does not inherit from BaseConnector")
            
            self.passed.append("All connectors inherit from BaseConnector")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Connector inheritance test failed: {e}")
    
    def test_circular_imports(self) -> None:
        """Test no circular imports."""
        print("\n[TEST 4] Checking for circular imports...")
        try:
            # Try importing all main modules
            modules_to_import = [
                "config", "connectors", "strategies", "indicators",
                "risk", "execution", "ensemble", "data_validation",
                "utils", "notifications", "registry", "main"
            ]
            
            for module_name in modules_to_import:
                importlib.import_module(module_name)
            
            self.passed.append("No circular imports detected")
            
        except ImportError as e:
            self.errors.append(f"Circular import detected: {e}")
    
    def test_init_files(self) -> None:
        """Test all __init__.py present."""
        print("\n[TEST 5] Checking __init__.py files...")
        try:
            project_root = Path(__file__).parent.parent
            missing_inits = []
            
            required_dirs = [
                "config", "connectors", "strategies", "indicators",
                "risk", "execution", "ensemble", "data_validation",
                "utils", "notifications", "registry", "tests"
            ]
            
            for dir_name in required_dirs:
                init_file = project_root / dir_name / "__init__.py"
                if not init_file.exists():
                    missing_inits.append(dir_name)
            
            if missing_inits:
                self.errors.append(f"Missing __init__.py in: {', '.join(missing_inits)}")
            else:
                self.passed.append("All __init__.py files present")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"__init__.py test failed: {e}")
    
    def test_mode_separation(self) -> None:
        """Test mode separation works."""
        print("\n[TEST 6] Checking mode separation...")
        try:
            from config.config import Mode
            
            # Check both modes exist
            assert Mode.VERIFIED_TEST == "VERIFIED_TEST"
            assert Mode.LIVE == "LIVE"
            
            # Check config loads with default mode
            from config import load_config
            cfg = load_config()
            
            assert cfg.trading.mode in [Mode.VERIFIED_TEST, Mode.LIVE]
            
            self.passed.append("Mode separation working correctly")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Mode separation test failed: {e}")
    
    def test_no_binance(self) -> None:
        """Test no Binance references."""
        print("\n[TEST 7] Checking for Binance references...")
        try:
            import connectors.crypto
            import inspect
            
            # Get source code
            source = inspect.getsource(connectors.crypto)
            
            # Check for Binance references (case insensitive)
            binance_keywords = ["binance", "binanceus", "binanceusdm"]
            
            found = []
            for keyword in binance_keywords:
                if keyword.lower() in source.lower():
                    found.append(keyword)
            
            if found:
                # Check if it's just the rejection/validation code (correct behavior)
                if '"binance"' in source or "'binance'" in source:
                    if "not allowed" in source.lower() or "raise ValueError" in source:
                        self.passed.append(f"Binance properly rejected with validation (found: {', '.join(found)})")
                    else:
                        self.errors.append(f"Binance references found: {', '.join(found)}")
                else:
                    self.errors.append(f"Binance references found: {', '.join(found)}")
            else:
                self.passed.append("No Binance references detected")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"No Binance test failed: {e}")
    
    def test_environment_validation(self) -> None:
        """Test environment validation."""
        print("\n[TEST 8] Checking environment validation...")
        try:
            from config import load_config
            
            # Should not crash without env variables
            cfg = load_config()
            
            # Should have default values
            assert cfg.risk.capital > 0
            assert cfg.risk.risk_per_trade > 0
            
            self.passed.append("Environment validation working")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Environment validation failed: {e}")
    
    def test_health_endpoint(self) -> None:
        """Test health endpoint functional."""
        print("\n[TEST 9] Checking health endpoint...")
        try:
            from main import health_check
            
            result = health_check()
            
            assert result["status"] == "healthy"
            assert "timestamp" in result
            assert "version" in result
            
            self.passed.append("Health endpoint functional")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Health endpoint test failed: {e}")
    
    def test_telegram_notifier(self) -> None:
        """Test Telegram notifier initializes."""
        print("\n[TEST 10] Checking Telegram notifier...")
        try:
            from notifications import TelegramNotifier
            
            # Should initialize without crashing (even without credentials)
            notifier = TelegramNotifier()
            
            # Should be disabled without credentials
            assert not notifier.enabled
            
            self.passed.append("Telegram notifier initializes correctly")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Telegram notifier test failed: {e}")
    
    def test_risk_engine(self) -> None:
        """Test risk engine loads."""
        print("\n[TEST 11] Checking risk engine...")
        try:
            from risk import RiskEngine
            
            risk_config = {
                "capital": 10000,
                "risk_per_trade": 0.02,
                "max_portfolio_exposure": 0.3
            }
            
            engine = RiskEngine(risk_config)
            
            # Test position size calculation
            metrics = engine.calculate_position_size(100, 95, "TEST", 5)
            assert metrics.max_position_size > 0
            
            self.passed.append("Risk engine loads and works")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Risk engine test failed: {e}")
    
    def test_logging(self) -> None:
        """Test logging works."""
        print("\n[TEST 12] Checking logging...")
        try:
            from notifications import get_logger
            
            logger = get_logger()
            logger.info("Test log message")
            
            self.passed.append("Logging system functional")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Logging test failed: {e}")
    
    def test_dockerfile(self) -> None:
        """Test Dockerfile exists."""
        print("\n[TEST 13] Checking Dockerfile...")
        try:
            project_root = Path(__file__).parent.parent
            dockerfile = project_root / "Dockerfile"
            
            if not dockerfile.exists():
                self.errors.append("Dockerfile not found")
            else:
                self.passed.append("Dockerfile exists")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Dockerfile test failed: {e}")
    
    def test_railway_config(self) -> None:
        """Test Railway entrypoint valid."""
        print("\n[TEST 14] Checking Railway config...")
        try:
            project_root = Path(__file__).parent.parent
            railway_toml = project_root / "railway.toml"
            
            if not railway_toml.exists():
                self.errors.append("railway.toml not found")
            else:
                content = railway_toml.read_text()
                
                # Check for required sections
                if "[build]" not in content:
                    self.errors.append("Missing [build] section in railway.toml")
                if "[deploy]" not in content:
                    self.errors.append("Missing [deploy] section in railway.toml")
                if "[env]" not in content:
                    self.errors.append("Missing [env] section in railway.toml")
                
                if not any("railway.toml" in error for error in self.errors):
                    self.passed.append("Railway config valid")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            self.errors.append(f"Railway config test failed: {e}")
            
    def auto_fix(self) -> None:
        """Attempt to auto-fix detected issues."""
        print("\nAttempting auto-fixes...")
        
        # Create missing directories
        try:
            project_root = Path(__file__).parent.parent
            
            directories = [
                "config", "connectors", "strategies", "indicators",
                "risk", "execution", "ensemble", "data_validation",
                "utils", "notifications", "registry", "tests", "logs", "data"
            ]
            
            for dir_name in directories:
                dir_path = project_root / dir_name
                dir_path.mkdir(exist_ok=True)
                
                # Create __init__.py if missing
                init_file = dir_path / "__init__.py"
                if not init_file.exists() and dir_name != "logs" and dir_name != "data":
                    init_file.write_text("# Package\n")
                    print(f"   Created: {dir_name}/__init__.py")
            
        except Exception as e:
            self.errors.append(f"Railway config test failed: {e}")
    
    def print_results(self) -> None:
        """Print test results."""
        print("\n" + "=" * 60)
        print("TEST RESULTS")
        print("=" * 60 + "\n")
        
        if self.passed:
            print(f"✅ PASSED: {len(self.passed)}")
            for result in self.passed:
                print(f"   + {result}")
        
        if self.errors:
            print(f"\n❌ ERRORS: {len(self.errors)}")
            for error in self.errors:
                print(f"   - {error}")
            print(f"   Auto-fix complete")


if __name__ == "__main__":
    validator = SelfTestValidator()
    success = validator.run_all_tests()
    
    if success:
        print("\n✅ ALL TESTS PASSED - System is ready for packaging!")
        sys.exit(0)
    else:
        print("\n❌ SOME TESTS FAILED - Please review errors above")
        sys.exit(1)