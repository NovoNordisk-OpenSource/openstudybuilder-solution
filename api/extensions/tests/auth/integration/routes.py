"""
This list must contain all routes of the Extensions API application as (path:str, method:str, required_roles:Set[str])
"""

ADMIN_WRITE = "Admin.Write"
ADMIN_READ = "Admin.Read"
LIBRARY_READ = "Library.Read"

ALL_ROUTES_METHODS_ROLES = (
    ("/hello/nodes-count", "GET", {ADMIN_READ}),
    ("/consumer-sample/ct-terms", "GET", {LIBRARY_READ}),
)
