"""
Wraps the undocumented Windows IPolicyConfig COM interface, which is the
same mechanism the Settings app / Sound Control Panel use internally to
change the default playback device. There is no public Core Audio API for
this - it has to be called this way. It has been stable since Windows 7 and
is still the standard technique used by third-party device switchers on
Windows 10 and 11.
"""
import comtypes
from comtypes import GUID, COMMETHOD, HRESULT, IUnknown, CLSCTX_ALL
from ctypes import c_wchar_p, c_int, c_void_p, POINTER

CLSID_POLICY_CONFIG_CLIENT = GUID("{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}")
IID_IPOLICY_CONFIG = GUID("{F8679F50-850A-41CF-9C72-430F290290C8}")


class ERole:
    CONSOLE = 0
    MULTIMEDIA = 1
    COMMUNICATIONS = 2


class IPolicyConfig(IUnknown):
    """Only SetDefaultEndpoint is actually used; the other methods are
    declared solely to keep the vtable slot order correct."""

    _case_insensitive_ = True
    _iid_ = IID_IPOLICY_CONFIG
    _methods_ = [
        COMMETHOD([], HRESULT, "GetMixFormat",
                  (["in"], c_wchar_p, "device_id"),
                  (["out"], POINTER(c_void_p), "format")),
        COMMETHOD([], HRESULT, "GetDeviceFormat",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_int, "default"),
                  (["out"], POINTER(c_void_p), "format")),
        COMMETHOD([], HRESULT, "ResetDeviceFormat",
                  (["in"], c_wchar_p, "device_id")),
        COMMETHOD([], HRESULT, "SetDeviceFormat",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_void_p, "endpoint_format"),
                  (["in"], c_void_p, "mix_format")),
        COMMETHOD([], HRESULT, "GetProcessingPeriod",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_int, "default"),
                  (["out"], POINTER(c_void_p), "default_period"),
                  (["out"], POINTER(c_void_p), "minimum_period")),
        COMMETHOD([], HRESULT, "SetProcessingPeriod",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_void_p, "period")),
        COMMETHOD([], HRESULT, "GetShareMode",
                  (["in"], c_wchar_p, "device_id"),
                  (["out"], POINTER(c_void_p), "mode")),
        COMMETHOD([], HRESULT, "SetShareMode",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_void_p, "mode")),
        COMMETHOD([], HRESULT, "GetPropertyValue",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_int, "fx_store"),
                  (["in"], c_void_p, "key"),
                  (["out"], POINTER(c_void_p), "value")),
        COMMETHOD([], HRESULT, "SetPropertyValue",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_int, "fx_store"),
                  (["in"], c_void_p, "key"),
                  (["in"], c_void_p, "value")),
        COMMETHOD([], HRESULT, "SetDefaultEndpoint",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_int, "role")),
        COMMETHOD([], HRESULT, "SetEndpointVisibility",
                  (["in"], c_wchar_p, "device_id"),
                  (["in"], c_int, "visible")),
    ]


def _get_policy_config():
    try:
        comtypes.CoInitialize()
    except OSError:
        pass  # already initialized on this thread
    return comtypes.CoCreateInstance(CLSID_POLICY_CONFIG_CLIENT, IPolicyConfig, CLSCTX_ALL)


def set_default_endpoint_all_roles(device_id: str):
    """Sets device_id as the default endpoint for all three roles (console,
    multimedia, communications) - the same as clicking it in Windows Settings."""
    policy_config = _get_policy_config()
    last_error = None
    for role in (ERole.CONSOLE, ERole.MULTIMEDIA, ERole.COMMUNICATIONS):
        try:
            policy_config.SetDefaultEndpoint(device_id, role)
        except Exception as e:
            last_error = e
    if last_error is not None:
        raise last_error
