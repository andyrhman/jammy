"""
Thin wrapper around pycaw for listing playback (output) devices and reading
the current default device. Setting the default device goes through
policy_config.py, since pycaw only handles volume, not switching defaults.
"""
import comtypes

try:
    from pycaw.utils import AudioUtilities
except ImportError:  # older pycaw releases
    from pycaw.pycaw import AudioUtilities

try:
    from pycaw.constants import DEVICE_STATE, EDataFlow
except ImportError:  # older pycaw releases bundled these differently
    from pycaw.pycaw import DEVICE_STATE, EDataFlow

from policy_config import set_default_endpoint_all_roles


def _enum_value(member):
    return getattr(member, "value", member)


def _ensure_com():
    try:
        comtypes.CoInitialize()
    except OSError:
        pass  # already initialized on this thread - fine


def list_output_devices():
    """Returns [{'id': str, 'name': str}, ...] for active playback devices."""
    _ensure_com()
    try:
        enumerator = AudioUtilities.GetDeviceEnumerator()
        collection = enumerator.EnumAudioEndpoints(
            _enum_value(EDataFlow.eRender), _enum_value(DEVICE_STATE.ACTIVE)
        )
        count = collection.GetCount()
        devices = []
        for i in range(count):
            raw_device = collection.Item(i)
            wrapped = AudioUtilities.CreateDevice(raw_device)
            devices.append({"id": wrapped.id, "name": wrapped.FriendlyName})
        return devices
    except Exception:
        # Fallback for pycaw versions where the internals above differ.
        devices = []
        for d in AudioUtilities.GetAllDevices():
            try:
                if d.state == _enum_value(DEVICE_STATE.ACTIVE):
                    devices.append({"id": d.id, "name": d.FriendlyName})
            except Exception:
                continue
        return devices


def get_default_output_device():
    _ensure_com()
    try:
        speaker = AudioUtilities.GetSpeakers()
        wrapped = AudioUtilities.CreateDevice(speaker)
        return {"id": wrapped.id, "name": wrapped.FriendlyName}
    except Exception:
        return None


def set_default_output_device(device_id: str):
    _ensure_com()
    set_default_endpoint_all_roles(device_id)
