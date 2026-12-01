class DhanConnectorError(RuntimeError):
    """Sanitized connector failure; never contains credentials or raw response bodies."""


class DhanAuthenticationError(DhanConnectorError):
    pass


class DhanEntitlementError(DhanConnectorError):
    pass


class DhanUnavailableError(DhanConnectorError):
    pass


class DhanProtocolError(DhanConnectorError):
    pass
