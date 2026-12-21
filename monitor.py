"""Read or set VCP brightness of a single DDC/CI device. Run in an isolated process."""
import sys, ctypes as C, json, time
from ctypes import wintypes as W
import win32api

class Physical(C.Structure):
    _fields_ = [('handle', W.HANDLE), ('label', W.WCHAR * 128)]

dx = C.WinDLL('dxva2', use_last_error=True)
def fn(name, *args):
    f = getattr(dx, name)
    f.argtypes, f.restype = list(args), W.BOOL
    return f

count = fn('GetNumberOfPhysicalMonitorsFromHMONITOR', W.HANDLE, C.POINTER(W.DWORD))
get = fn('GetPhysicalMonitorsFromHMONITOR', W.HANDLE, W.DWORD, C.POINTER(Physical))
release = fn('DestroyPhysicalMonitors', W.DWORD, C.POINTER(Physical))
read = fn('GetVCPFeatureAndVCPFeatureReply', W.HANDLE, W.BYTE, C.c_void_p, C.POINTER(W.DWORD), C.POINTER(W.DWORD))
write = fn('SetVCPFeature', W.HANDLE, W.BYTE, W.DWORD)
limited = '未能访问显示器亮度。请检查 DDC/CI、HDR、连接线和显示器模式。'

def current(h):
    kind, value, maximum = W.DWORD(), W.DWORD(), W.DWORD()
    high = fn('GetMonitorBrightness', W.HANDLE, *[C.POINTER(W.DWORD)]*3)
    for i in range(3):
        if i: time.sleep(.3*i)
        args = [C.byref(x) for x in [kind, value, maximum]]
        ok = high(h, *args) and kind.value == 0 if i == 1 else read(h, 0x10, *args)
        if ok and maximum.value and value.value <= maximum.value:
            return round(value.value * 100 / maximum.value), maximum.value
    raise RuntimeError(limited)

def measure(target=None, expected=None):
    screens = win32api.EnumDisplayMonitors()
    if len(screens) != 1:
        raise RuntimeError('需要恰好一台活动显示器。已停止写入，请检查外接屏连接。')
    mon = screens[0][0]
    name = win32api.GetMonitorInfo(mon)['Device']
    code = win32api.EnumDisplayDevices(name, 0).DeviceID.split('\\')[1]
    label = 'H25T7-5' if code == 'SKG2533' else code
    if target is not None and (expected != code or not 0 <= target <= 100):
        raise RuntimeError('设备已更换，请重新检测后再调整亮度。')
    n = W.DWORD()
    if not count(int(mon), C.byref(n)) or n.value != 1:
        raise RuntimeError('没有唯一可用的物理显示器，请检查连接。')
    items = (Physical * 1)()
    if not get(int(mon), 1, items):
        raise RuntimeError(limited)
    try:
        h = items[0].handle
        value, maximum = current(h)
        result = dict(code=code, name=label, value=value, error='')
        if target is not None and value != target:
            raw = round(target * maximum / 100)
            if not write(h, 0x10, raw):
                raise RuntimeError(limited)
            for delay in (.35, .7):
                time.sleep(delay)
                value, _ = current(h)
                result['value'] = value
                if value == round(raw * 100 / maximum):
                    break
            else:
                result['error'] = f'目标 {target}%，设备回读 {value}%。请检查 HDR、节能模式或 DDC/CI。'
        return result
    except RuntimeError as exc:
        return dict(code=code,name=label,value=None,error=str(exc))
    finally:
        release(1, items)

def probe(target=None, expected=None):
    try:
        return measure(target, expected)
    except RuntimeError as exc:
        return {'error': str(exc)}
    except Exception:
        return {'error':'没有可读取的外接显示器，请检查连接并重试。'}

def probe_worker(sender, target, expected):
    with sender:
        sender.send(probe(target, expected))

if __name__ == '__main__':
    print(json.dumps(probe()))
