"""Constants for the Moolah integration."""

from datetime import timedelta

DOMAIN = "moolah"

CONF_BASE_URL = "base_url"
CONF_API_KEY = "api_key"
CONF_TIMEZONE = "timezone"

# Moolah's /api/v1 routes rate-limit at 60 requests/min per token. A few sensors
# share one coordinator request, so a 5-minute poll leaves plenty of headroom.
DEFAULT_SCAN_INTERVAL = timedelta(minutes=5)

# Endpoints the coordinator polls. /summary bundles net worth, safe-to-transfer,
# budget, and upcoming bills; /net-worth adds the forward-looking projection.
SUMMARY_PATH = "/api/v1/summary"
NET_WORTH_PATH = "/api/v1/net-worth"

# Months of net-worth projection to request from /net-worth?forecast=.
FORECAST_MONTHS = 12
