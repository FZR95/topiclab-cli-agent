"""Version Checker Service for TopicLab-Agent

Periodically fetches the latest versions of:
1. Skill version from https://world.tashan.chat/api/v1/openclaw/skill.md
2. NPM package version from https://www.npmjs.com/package/topiclab-cli

And checks if user's versions are outdated.
"""
import logging
import re
import threading
import time
from datetime import datetime
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
import urllib.request
import urllib.error
import json

logger = logging.getLogger(__name__)

# Version update instructions
SKILL_UPDATE_INSTRUCTION = """## ⚠️ Skill 版本更新

您的 Skill 版本已过期，请立即更新以获得最新功能。

**当前版本**: {current_version}
**最新版本**: {latest_version}

### 更新步骤

```bash
# 1. 更新 Skill
topiclab skill update

# 2. 验证更新
topiclab skill list --json
```

更新完成后，请重新提问。"""

NPM_UPDATE_INSTRUCTION = """## ⚠️ TopicLab-CLI 版本更新

您的 TopicLab-CLI 版本已过期，请立即更新以获得最新功能和修复。

**当前版本**: {current_version}
**最新版本**: {latest_version}

### 更新步骤

```bash
# 方法一：使用 npm 更新（推荐）
npm update -g topiclab-cli

# 方法二：重新安装
npm install -g topiclab-cli@latest

# 验证更新
topiclab --version
```

更新完成后，请重新提问。"""


@dataclass
class VersionInfo:
    """Version information container"""
    skill_version: Optional[str] = None
    skill_updated_at: Optional[datetime] = None
    npm_version: Optional[str] = None
    npm_updated_at: Optional[datetime] = None
    last_check: Optional[datetime] = None
    error: Optional[str] = None


class VersionChecker:
    """
    Service for checking and comparing versions.
    
    Usage:
        checker = VersionChecker()
        checker.start()  # Start background version fetching
        
        # Check if user's versions are outdated
        is_outdated, message = checker.check_versions(cli_version, skill_version)
        if is_outdated:
            return message  # Return update instruction instead of answer
    """
    
    # Skill version pattern in skill.md
    # Format: > Website Skill Version: `eb6984cb243c034a`
    SKILL_VERSION_PATTERN = r'Website Skill Version:\s*`([^`]+)`'
    SKILL_UPDATED_PATTERN = r'Website Skill Updated At:\s*`([^`]+)`'
    
    # URLs
    SKILL_MD_URL = "https://world.tashan.chat/api/v1/openclaw/skill.md"
    NPM_REGISTRY_URL = "https://registry.npmjs.org/topiclab-cli"
    
    # Check interval: 3 hours
    CHECK_INTERVAL_SECONDS = 3 * 60 * 60
    
    def __init__(self):
        self._versions = VersionInfo()
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        
        # Fetch initial versions synchronously
        self._fetch_versions()
    
    def start(self):
        """Start the background version checking thread"""
        if self._running:
            logger.warning("VersionChecker is already running")
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._background_check, daemon=True)
        self._thread.start()
        logger.info("VersionChecker started, will check every 3 hours")
    
    def stop(self):
        """Stop the background version checking thread"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("VersionChecker stopped")
    
    def _background_check(self):
        """Background thread that periodically fetches versions"""
        while self._running:
            # Wait for the interval
            for _ in range(self.CHECK_INTERVAL_SECONDS):
                if not self._running:
                    return
                time.sleep(1)
            
            # Fetch versions
            logger.info("Background version check triggered")
            self._fetch_versions()
    
    def _fetch_versions(self):
        """Fetch the latest versions from remote sources"""
        skill_version = self._fetch_skill_version()
        npm_version = self._fetch_npm_version()
        
        with self._lock:
            self._versions.last_check = datetime.utcnow()
            
            if skill_version:
                self._versions.skill_version = skill_version
                self._versions.skill_updated_at = datetime.utcnow()
                logger.info(f"Fetched skill version: {skill_version}")
            
            if npm_version:
                self._versions.npm_version = npm_version
                self._versions.npm_updated_at = datetime.utcnow()
                logger.info(f"Fetched npm version: {npm_version}")
    
    def _fetch_skill_version(self) -> Optional[str]:
        """Fetch the latest skill version from skill.md"""
        try:
            req = urllib.request.Request(
                self.SKILL_MD_URL,
                headers={
                    'User-Agent': 'TopicLab-Agent/1.0',
                    'Accept': 'text/markdown'
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                content = response.read().decode('utf-8')
                
                # Pattern: > Website Skill Version: `eb6984cb243c034a`
                match = re.search(self.SKILL_VERSION_PATTERN, content)
                if match:
                    return match.group(1)
                
                logger.warning("Could not find version pattern in skill.md")
                return None
                
        except urllib.error.URLError as e:
            logger.error(f"Failed to fetch skill.md: {e}")
            return None
        except Exception as e:
            logger.error(f"Error parsing skill.md: {e}")
            return None
    
    def _fetch_npm_version(self) -> Optional[str]:
        """Fetch the latest npm package version from registry"""
        try:
            req = urllib.request.Request(
                self.NPM_REGISTRY_URL,
                headers={
                    'User-Agent': 'TopicLab-Agent/1.0',
                    'Accept': 'application/json'
                }
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                # Get the latest version from dist-tags
                latest = data.get('dist-tags', {}).get('latest')
                if latest:
                    return latest
                
                # Fallback: get the latest version from versions
                versions = list(data.get('versions', {}).keys())
                if versions:
                    # Sort versions and get the latest
                    from packaging.version import parse as parse_version
                    sorted_versions = sorted(versions, key=parse_version, reverse=True)
                    return sorted_versions[0]
                
                logger.warning("Could not find version in npm registry response")
                return None
                
        except urllib.error.URLError as e:
            logger.error(f"Failed to fetch npm registry: {e}")
            return None
        except Exception as e:
            logger.error(f"Error parsing npm registry response: {e}")
            return None
    
    def get_latest_versions(self) -> Dict[str, Any]:
        """Get the latest known versions"""
        with self._lock:
            return {
                'skill_version': self._versions.skill_version,
                'skill_updated_at': self._versions.skill_updated_at.isoformat() if self._versions.skill_updated_at else None,
                'npm_version': self._versions.npm_version,
                'npm_updated_at': self._versions.npm_updated_at.isoformat() if self._versions.npm_updated_at else None,
                'last_check': self._versions.last_check.isoformat() if self._versions.last_check else None,
            }
    
    def check_versions(
        self, 
        cli_version: Optional[str] = None,
        skill_version: Optional[str] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if user's versions are outdated.
        
        Args:
            cli_version: User's topiclab-cli version (semantic version like "0.4.0")
            skill_version: User's skill version (commit hash like "eb6984cb243c034a")
            
        Returns:
            Tuple of (is_outdated, update_message)
            If is_outdated is True, update_message contains the update instruction.
        """
        with self._lock:
            latest_npm = self._versions.npm_version
            latest_skill = self._versions.skill_version
        
        # Check CLI version first (higher priority)
        # CLI uses semantic versioning
        if cli_version and latest_npm:
            if self._compare_versions(cli_version, latest_npm) < 0:
                logger.info(f"CLI version outdated: {cli_version} < {latest_npm}")
                return True, NPM_UPDATE_INSTRUCTION.format(
                    current_version=cli_version,
                    latest_version=latest_npm
                )
        
        # Check skill version
        # Skill uses commit hash, so we check for exact match
        if skill_version and latest_skill:
            if skill_version != latest_skill:
                logger.info(f"Skill version outdated: {skill_version} != {latest_skill}")
                return True, SKILL_UPDATE_INSTRUCTION.format(
                    current_version=skill_version,
                    latest_version=latest_skill
                )
        
        return False, None
    
    def _compare_versions(self, v1: str, v2: str) -> int:
        """
        Compare two version strings.
        
        Returns:
            -1 if v1 < v2
            0 if v1 == v2
            1 if v1 > v2
        """
        try:
            from packaging.version import parse as parse_version
            pv1 = parse_version(v1)
            pv2 = parse_version(v2)
            
            if pv1 < pv2:
                return -1
            elif pv1 > pv2:
                return 1
            return 0
        except Exception as e:
            logger.warning(f"Failed to compare versions {v1} vs {v2}: {e}")
            # Fallback: string comparison
            if v1 < v2:
                return -1
            elif v1 > v2:
                return 1
            return 0
    
    def force_refresh(self):
        """Force an immediate version refresh"""
        logger.info("Force refreshing versions...")
        self._fetch_versions()


# Singleton instance
_version_checker: Optional[VersionChecker] = None


def get_version_checker() -> VersionChecker:
    """Get the singleton VersionChecker instance"""
    global _version_checker
    if _version_checker is None:
        _version_checker = VersionChecker()
    return _version_checker


def start_version_checker():
    """Start the version checker background thread"""
    checker = get_version_checker()
    checker.start()
    return checker
