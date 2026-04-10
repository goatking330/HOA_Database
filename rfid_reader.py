import argparse
import ctypes
import sys
import time
import winsound
from ctypes import wintypes
from dataclasses import dataclass
from datetime import datetime
from typing import Callable


TARGET_VENDOR_ID = 0x0416
TARGET_PRODUCT_ID = 0xB030
ACTIVE_SEQUENCE_START = 0x06

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
FILE_SHARE_READ = 0x1
FILE_SHARE_WRITE = 0x2
OPEN_EXISTING = 3
FILE_FLAG_OVERLAPPED = 0x40000000
WAIT_OBJECT_0 = 0x0
WAIT_TIMEOUT = 0x102
ERROR_IO_PENDING = 997
ERROR_NO_MORE_ITEMS = 259
DIGCF_PRESENT = 0x2
DIGCF_DEVICEINTERFACE = 0x10

ULONG_PTR = ctypes.c_size_t


class RFIDReaderError(RuntimeError):
    pass


class RFIDReaderNotFoundError(RFIDReaderError):
    pass


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class SP_DEVICE_INTERFACE_DATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("InterfaceClassGuid", GUID),
        ("Flags", wintypes.DWORD),
        ("Reserved", ctypes.c_void_p),
    ]


class SP_DEVICE_INTERFACE_DETAIL_DATA_W(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("DevicePath", wintypes.WCHAR * 4096),
    ]


class HIDD_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("Size", wintypes.ULONG),
        ("VendorID", wintypes.USHORT),
        ("ProductID", wintypes.USHORT),
        ("VersionNumber", wintypes.USHORT),
    ]


class HIDP_CAPS(ctypes.Structure):
    _fields_ = [
        ("Usage", wintypes.USHORT),
        ("UsagePage", wintypes.USHORT),
        ("InputReportByteLength", wintypes.USHORT),
        ("OutputReportByteLength", wintypes.USHORT),
        ("FeatureReportByteLength", wintypes.USHORT),
        ("Reserved", wintypes.USHORT * 17),
        ("NumberLinkCollectionNodes", wintypes.USHORT),
        ("NumberInputButtonCaps", wintypes.USHORT),
        ("NumberInputValueCaps", wintypes.USHORT),
        ("NumberInputDataIndices", wintypes.USHORT),
        ("NumberOutputButtonCaps", wintypes.USHORT),
        ("NumberOutputValueCaps", wintypes.USHORT),
        ("NumberOutputDataIndices", wintypes.USHORT),
        ("NumberFeatureButtonCaps", wintypes.USHORT),
        ("NumberFeatureValueCaps", wintypes.USHORT),
        ("NumberFeatureDataIndices", wintypes.USHORT),
    ]


class OVERLAPPED(ctypes.Structure):
    _fields_ = [
        ("Internal", ULONG_PTR),
        ("InternalHigh", ULONG_PTR),
        ("Offset", wintypes.DWORD),
        ("OffsetHigh", wintypes.DWORD),
        ("hEvent", wintypes.HANDLE),
    ]


setupapi = ctypes.WinDLL("setupapi", use_last_error=True)
hid = ctypes.WinDLL("hid", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

setupapi.SetupDiGetClassDevsW.restype = ctypes.c_void_p
setupapi.SetupDiGetClassDevsW.argtypes = [
    ctypes.POINTER(GUID),
    wintypes.LPCWSTR,
    wintypes.HWND,
    wintypes.DWORD,
]
setupapi.SetupDiEnumDeviceInterfaces.restype = wintypes.BOOL
setupapi.SetupDiEnumDeviceInterfaces.argtypes = [
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.POINTER(GUID),
    wintypes.DWORD,
    ctypes.POINTER(SP_DEVICE_INTERFACE_DATA),
]
setupapi.SetupDiGetDeviceInterfaceDetailW.restype = wintypes.BOOL
setupapi.SetupDiGetDeviceInterfaceDetailW.argtypes = [
    ctypes.c_void_p,
    ctypes.POINTER(SP_DEVICE_INTERFACE_DATA),
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.c_void_p,
]
setupapi.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]

hid.HidD_GetHidGuid.argtypes = [ctypes.POINTER(GUID)]
hid.HidD_GetAttributes.restype = wintypes.BOOL
hid.HidD_GetAttributes.argtypes = [wintypes.HANDLE, ctypes.POINTER(HIDD_ATTRIBUTES)]
hid.HidD_GetManufacturerString.restype = wintypes.BOOL
hid.HidD_GetManufacturerString.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetProductString.restype = wintypes.BOOL
hid.HidD_GetProductString.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetSerialNumberString.restype = wintypes.BOOL
hid.HidD_GetSerialNumberString.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.ULONG]
hid.HidD_GetPreparsedData.restype = wintypes.BOOL
hid.HidD_GetPreparsedData.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p)]
hid.HidD_FreePreparsedData.restype = wintypes.BOOL
hid.HidD_FreePreparsedData.argtypes = [ctypes.c_void_p]
hid.HidP_GetCaps.restype = wintypes.ULONG
hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.POINTER(HIDP_CAPS)]
hid.HidD_SetNumInputBuffers.restype = wintypes.BOOL
hid.HidD_SetNumInputBuffers.argtypes = [wintypes.HANDLE, wintypes.ULONG]

kernel32.CreateFileW.restype = wintypes.HANDLE
kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.c_void_p,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.HANDLE,
]
kernel32.ReadFile.restype = wintypes.BOOL
kernel32.ReadFile.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(OVERLAPPED),
]
kernel32.WriteFile.restype = wintypes.BOOL
kernel32.WriteFile.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
    ctypes.POINTER(OVERLAPPED),
]
kernel32.GetOverlappedResult.restype = wintypes.BOOL
kernel32.GetOverlappedResult.argtypes = [
    wintypes.HANDLE,
    ctypes.POINTER(OVERLAPPED),
    ctypes.POINTER(wintypes.DWORD),
    wintypes.BOOL,
]
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.CreateEventW.argtypes = [
    ctypes.c_void_p,
    wintypes.BOOL,
    wintypes.BOOL,
    wintypes.LPCWSTR,
]
kernel32.WaitForSingleObject.restype = wintypes.DWORD
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.CancelIoEx.restype = wintypes.BOOL
kernel32.CancelIoEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(OVERLAPPED)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


@dataclass
class HidDeviceInfo:
    path: str
    vendor_id: int
    product_id: int
    version_number: int
    manufacturer: str
    product: str
    serial_number: str
    usage_page: int
    usage: int
    input_report_length: int
    output_report_length: int
    feature_report_length: int


@dataclass
class UIDReadResult:
    device: HidDeviceInfo
    counter_start: int
    counter_end: int
    uid: str | None
    target_count: int
    status_label: str
    status_word_hex: str | None
    read_hex: str | None
    payload_hex: str | None

    @property
    def found(self) -> bool:
        return self.uid is not None

    @property
    def summary(self) -> str:
        return f"InListPassiveTarget / {self.status_label} / targets={self.target_count}"


def _require_windows() -> None:
    if sys.platform != "win32":
        raise RFIDReaderError("This module currently supports Windows only.")


def _hid_string(handle: wintypes.HANDLE, getter: Callable[..., bool]) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    if getter(handle, ctypes.byref(buffer), ctypes.sizeof(buffer)):
        return buffer.value
    return ""


def _create_file(path: str, access: int, flags: int = 0) -> wintypes.HANDLE:
    return kernel32.CreateFileW(
        path,
        access,
        FILE_SHARE_READ | FILE_SHARE_WRITE,
        None,
        OPEN_EXISTING,
        flags,
        None,
    )


def _invalid_handle_value() -> int:
    return ctypes.c_void_p(-1).value


def _openable_handle(path: str, access: int, flags: int = 0) -> wintypes.HANDLE:
    handle = _create_file(path, access, flags)
    if handle == _invalid_handle_value():
        raise OSError(ctypes.get_last_error(), f"CreateFileW failed for {path}")
    return handle


def _hid_caps(handle: wintypes.HANDLE) -> HIDP_CAPS:
    preparsed_data = ctypes.c_void_p()
    if not hid.HidD_GetPreparsedData(handle, ctypes.byref(preparsed_data)):
        raise OSError(ctypes.get_last_error(), "HidD_GetPreparsedData failed")
    try:
        caps = HIDP_CAPS()
        hid.HidP_GetCaps(preparsed_data, ctypes.byref(caps))
        return caps
    finally:
        hid.HidD_FreePreparsedData(preparsed_data)


def enumerate_hid_devices() -> list[HidDeviceInfo]:
    _require_windows()
    hid_guid = GUID()
    hid.HidD_GetHidGuid(ctypes.byref(hid_guid))
    device_info_set = setupapi.SetupDiGetClassDevsW(
        ctypes.byref(hid_guid),
        None,
        None,
        DIGCF_PRESENT | DIGCF_DEVICEINTERFACE,
    )
    devices: list[HidDeviceInfo] = []
    index = 0
    try:
        while True:
            interface_data = SP_DEVICE_INTERFACE_DATA()
            interface_data.cbSize = ctypes.sizeof(interface_data)
            ok = setupapi.SetupDiEnumDeviceInterfaces(
                device_info_set,
                None,
                ctypes.byref(hid_guid),
                index,
                ctypes.byref(interface_data),
            )
            if not ok:
                if ctypes.get_last_error() == ERROR_NO_MORE_ITEMS:
                    break
                index += 1
                continue

            required_size = wintypes.DWORD()
            setupapi.SetupDiGetDeviceInterfaceDetailW(
                device_info_set,
                ctypes.byref(interface_data),
                None,
                0,
                ctypes.byref(required_size),
                None,
            )
            detail = SP_DEVICE_INTERFACE_DETAIL_DATA_W()
            detail.cbSize = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
            ok = setupapi.SetupDiGetDeviceInterfaceDetailW(
                device_info_set,
                ctypes.byref(interface_data),
                ctypes.byref(detail),
                required_size.value,
                None,
                None,
            )
            if not ok:
                index += 1
                continue

            handle = _create_file(detail.DevicePath, 0)
            if handle == _invalid_handle_value():
                index += 1
                continue
            try:
                attributes = HIDD_ATTRIBUTES()
                attributes.Size = ctypes.sizeof(attributes)
                if not hid.HidD_GetAttributes(handle, ctypes.byref(attributes)):
                    index += 1
                    continue
                caps = _hid_caps(handle)
                devices.append(
                    HidDeviceInfo(
                        path=detail.DevicePath,
                        vendor_id=attributes.VendorID,
                        product_id=attributes.ProductID,
                        version_number=attributes.VersionNumber,
                        manufacturer=_hid_string(handle, hid.HidD_GetManufacturerString),
                        product=_hid_string(handle, hid.HidD_GetProductString),
                        serial_number=_hid_string(handle, hid.HidD_GetSerialNumberString),
                        usage_page=caps.UsagePage,
                        usage=caps.Usage,
                        input_report_length=caps.InputReportByteLength,
                        output_report_length=caps.OutputReportByteLength,
                        feature_report_length=caps.FeatureReportByteLength,
                    )
                )
            finally:
                kernel32.CloseHandle(handle)
            index += 1
    finally:
        setupapi.SetupDiDestroyDeviceInfoList(device_info_set)
    return devices


def find_reader(
    vendor_id: int = TARGET_VENDOR_ID,
    product_id: int = TARGET_PRODUCT_ID,
) -> HidDeviceInfo | None:
    for device in enumerate_hid_devices():
        if device.vendor_id == vendor_id and device.product_id == product_id:
            return device
    return None


def require_reader(
    vendor_id: int = TARGET_VENDOR_ID,
    product_id: int = TARGET_PRODUCT_ID,
) -> HidDeviceInfo:
    device = find_reader(vendor_id, product_id)
    if device is None:
        raise RFIDReaderNotFoundError("RFID reader not found.")
    return device


def _read_single_hid_report(handle: wintypes.HANDLE, report_length: int, timeout_ms: int) -> bytes | None:
    buffer = (ctypes.c_ubyte * report_length)()
    overlapped = OVERLAPPED()
    overlapped.hEvent = kernel32.CreateEventW(None, True, False, None)
    if not overlapped.hEvent:
        raise OSError(ctypes.get_last_error(), "CreateEventW failed")

    try:
        ok = kernel32.ReadFile(handle, buffer, report_length, None, ctypes.byref(overlapped))
        error_code = ctypes.get_last_error()
        if not ok and error_code != ERROR_IO_PENDING:
            raise OSError(error_code, "ReadFile failed")

        wait_status = kernel32.WaitForSingleObject(overlapped.hEvent, timeout_ms)
        if wait_status == WAIT_TIMEOUT:
            kernel32.CancelIoEx(handle, ctypes.byref(overlapped))
            return None
        if wait_status != WAIT_OBJECT_0:
            raise OSError(wait_status, "WaitForSingleObject failed")

        bytes_read = wintypes.DWORD()
        if not kernel32.GetOverlappedResult(handle, ctypes.byref(overlapped), ctypes.byref(bytes_read), False):
            raise OSError(ctypes.get_last_error(), "GetOverlappedResult failed")
        return bytes(buffer[: bytes_read.value])
    finally:
        kernel32.CloseHandle(overlapped.hEvent)


def _write_single_hid_report(handle: wintypes.HANDLE, report: bytes, timeout_ms: int) -> None:
    buffer = (ctypes.c_ubyte * len(report)).from_buffer_copy(report)
    overlapped = OVERLAPPED()
    overlapped.hEvent = kernel32.CreateEventW(None, True, False, None)
    if not overlapped.hEvent:
        raise OSError(ctypes.get_last_error(), "CreateEventW failed")

    try:
        ok = kernel32.WriteFile(handle, buffer, len(report), None, ctypes.byref(overlapped))
        error_code = ctypes.get_last_error()
        if not ok and error_code != ERROR_IO_PENDING:
            raise OSError(error_code, "WriteFile failed")

        wait_status = kernel32.WaitForSingleObject(overlapped.hEvent, timeout_ms)
        if wait_status == WAIT_TIMEOUT:
            kernel32.CancelIoEx(handle, ctypes.byref(overlapped))
            raise TimeoutError(f"HID write timed out after {timeout_ms} ms")
        if wait_status != WAIT_OBJECT_0:
            raise OSError(wait_status, "WaitForSingleObject failed during write")

        bytes_written = wintypes.DWORD()
        if not kernel32.GetOverlappedResult(handle, ctypes.byref(overlapped), ctypes.byref(bytes_written), False):
            raise OSError(ctypes.get_last_error(), "GetOverlappedResult failed during write")
    finally:
        kernel32.CloseHandle(overlapped.hEvent)


def _build_direct_pn53x_report(counter: int) -> bytes:
    command = bytes.fromhex("D44A0100")
    payload = b"\x00\xFF\x00\x00\x00" + bytes([len(command)]) + command
    active_length = len(payload) + 5
    prefix = bytes([0x01, active_length, counter & 0xFF])
    checksum = (0xFF - (sum(prefix + payload) & 0xFF)) & 0xFF
    active = bytes([0x00]) + prefix + payload + bytes([checksum, 0xFE])
    return active.ljust(65, b"\x00")


def _extract_active_payload(report: bytes | None) -> bytes:
    if not report or len(report) < 6:
        return b""
    active_length = report[2]
    active_end = min(1 + active_length, len(report))
    active = report[1:active_end]
    if len(active) < 5 or active[-1] not in {0xFD, 0xFE}:
        return b""
    return bytes(active[3:-2])


def _parse_uid_response(payload: bytes) -> tuple[str, str | None, int, str | None]:
    status_label = "empty"
    status_word_hex = None
    target_count = 0
    uid_hex = None
    if not payload:
        return status_label, status_word_hex, target_count, uid_hex

    body = payload[1:]
    if len(body) >= 2:
        status_word = body[-2:]
        status_word_hex = status_word.hex().upper()
        if status_word == b"\x90\x00":
            status_label = "ok"
        elif status_word == b"\x63\x00":
            status_label = "warning_or_no_card"
        body = body[:-2]

    if len(body) >= 3 and body[:2] == b"\xD5\x4B":
        data = body[2:]
        if data:
            target_count = int(data[0])
        if target_count > 0 and len(data) >= 6:
            uid_length = int(data[5])
            uid_start = 6
            uid_end = uid_start + uid_length
            if uid_length in {4, 7, 10} and uid_end <= len(data):
                uid_hex = data[uid_start:uid_end].hex().upper()
    return status_label, status_word_hex, target_count, uid_hex


def play_scan_beep() -> None:
    _require_windows()
    try:
        winsound.MessageBeep(winsound.MB_OK)
    except RuntimeError:
        try:
            winsound.Beep(1400, 120)
        except RuntimeError:
            pass


class RFIDReader:
    def __init__(
        self,
        vendor_id: int = TARGET_VENDOR_ID,
        product_id: int = TARGET_PRODUCT_ID,
        counter_start: int = ACTIVE_SEQUENCE_START,
        read_timeout_ms: int = 300,
        write_timeout_ms: int = 1000,
    ) -> None:
        _require_windows()
        self.vendor_id = vendor_id
        self.product_id = product_id
        self.counter = counter_start & 0xFF
        self.read_timeout_ms = read_timeout_ms
        self.write_timeout_ms = write_timeout_ms

    def find_device(self) -> HidDeviceInfo | None:
        return find_reader(self.vendor_id, self.product_id)

    def require_device(self) -> HidDeviceInfo:
        return require_reader(self.vendor_id, self.product_id)

    def reset_counter(self, counter_start: int = ACTIVE_SEQUENCE_START) -> None:
        self.counter = counter_start & 0xFF

    def poll(self) -> UIDReadResult:
        device = self.require_device()
        handle = _openable_handle(device.path, GENERIC_READ | GENERIC_WRITE, FILE_FLAG_OVERLAPPED)
        try:
            hid.HidD_SetNumInputBuffers(handle, 64)
            while True:
                stale = _read_single_hid_report(handle, device.input_report_length, 20)
                if stale is None:
                    break
            report = _build_direct_pn53x_report(self.counter)
            _write_single_hid_report(handle, report, self.write_timeout_ms)
            time.sleep(0.02)
            response = _read_single_hid_report(handle, device.input_report_length, self.read_timeout_ms)
        finally:
            kernel32.CloseHandle(handle)

        payload = _extract_active_payload(response)
        status_label, status_word_hex, target_count, uid_hex = _parse_uid_response(payload)
        result = UIDReadResult(
            device=device,
            counter_start=self.counter,
            counter_end=(self.counter + 2) & 0xFF,
            uid=uid_hex,
            target_count=target_count,
            status_label=status_label,
            status_word_hex=status_word_hex,
            read_hex=response.hex().upper() if response else None,
            payload_hex=payload.hex().upper() if payload else None,
        )
        self.counter = result.counter_end
        return result

    def read_uid_once(self) -> str | None:
        return self.poll().uid

    def scan_forever(
        self,
        on_uid: Callable[[UIDReadResult], None] | None = None,
        interval_ms: int = 250,
        beep_on_scan: bool = False,
        dedupe: bool = True,
    ) -> None:
        last_uid: str | None = None
        while True:
            result = self.poll()
            if result.uid:
                is_new = not dedupe or result.uid != last_uid
                if is_new:
                    if beep_on_scan:
                        play_scan_beep()
                    if on_uid is not None:
                        on_uid(result)
                last_uid = result.uid
            else:
                last_uid = None
            time.sleep(max(interval_ms, 0) / 1000.0)


def read_uid_once(
    vendor_id: int = TARGET_VENDOR_ID,
    product_id: int = TARGET_PRODUCT_ID,
    counter_start: int = ACTIVE_SEQUENCE_START,
    read_timeout_ms: int = 300,
    write_timeout_ms: int = 1000,
) -> str | None:
    reader = RFIDReader(
        vendor_id=vendor_id,
        product_id=product_id,
        counter_start=counter_start,
        read_timeout_ms=read_timeout_ms,
        write_timeout_ms=write_timeout_ms,
    )
    return reader.read_uid_once()


__all__ = [
    "ACTIVE_SEQUENCE_START",
    "HidDeviceInfo",
    "RFIDReader",
    "RFIDReaderError",
    "RFIDReaderNotFoundError",
    "TARGET_PRODUCT_ID",
    "TARGET_VENDOR_ID",
    "UIDReadResult",
    "enumerate_hid_devices",
    "find_reader",
    "play_scan_beep",
    "read_uid_once",
    "require_reader",
]


def _parse_hex_or_int(value: str) -> int:
    try:
        return int(str(value).strip(), 0)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid numeric value: {value!r}"
        ) from exc


def _timestamp_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _device_summary_text(device: HidDeviceInfo) -> str:
    manufacturer = str(device.manufacturer or "").strip() or "Unknown Manufacturer"
    product = str(device.product or "").strip() or "Unknown Product"
    return (
        f"{manufacturer} {product} "
        f"(VID=0x{device.vendor_id:04X} PID=0x{device.product_id:04X})"
    )


def _reader_from_args(args: argparse.Namespace) -> RFIDReader:
    return RFIDReader(
        vendor_id=args.vendor_id,
        product_id=args.product_id,
        counter_start=args.counter_start,
        read_timeout_ms=args.read_timeout_ms,
        write_timeout_ms=args.write_timeout_ms,
    )


def _print_reader_connected(device: HidDeviceInfo) -> None:
    print(f"[{_timestamp_text()}] Reader connected: {_device_summary_text(device)}")


def _run_status_command(args: argparse.Namespace) -> int:
    reader = _reader_from_args(args)
    device = reader.find_device()
    if not device:
        print(
            f"[{_timestamp_text()}] No compatible reader found "
            f"(VID=0x{args.vendor_id:04X} PID=0x{args.product_id:04X})."
        )
        return 1

    _print_reader_connected(device)
    print(f"Path: {device.path}")
    print(f"Input report length: {device.input_report_length}")
    print(f"Output report length: {device.output_report_length}")
    print(f"Usage page: {device.usage_page}")
    print(f"Usage: {device.usage}")
    if device.serial_number:
        print(f"Serial number: {device.serial_number}")
    return 0


def _run_once_command(args: argparse.Namespace) -> int:
    reader = _reader_from_args(args)
    try:
        result = reader.poll()
    except RFIDReaderNotFoundError:
        print(
            f"[{_timestamp_text()}] No compatible reader found "
            f"(VID=0x{args.vendor_id:04X} PID=0x{args.product_id:04X})."
        )
        return 1

    _print_reader_connected(result.device)
    if result.uid:
        if args.beep:
            play_scan_beep()
        print(
            f"[{_timestamp_text()}] CARD DETECTED "
            f"UID={result.uid} status={result.status_label} targets={result.target_count}"
        )
        if args.show_hex:
            print(f"Read hex: {result.read_hex}")
            print(f"Payload hex: {result.payload_hex}")
        return 0

    print(
        f"[{_timestamp_text()}] No card detected "
        f"(status={result.status_label}, targets={result.target_count})."
    )
    if args.show_hex:
        print(f"Read hex: {result.read_hex}")
        print(f"Payload hex: {result.payload_hex}")
    return 2


def _run_watch_command(args: argparse.Namespace) -> int:
    reader = _reader_from_args(args)
    try:
        device = reader.require_device()
    except RFIDReaderNotFoundError:
        print(
            f"[{_timestamp_text()}] No compatible reader found "
            f"(VID=0x{args.vendor_id:04X} PID=0x{args.product_id:04X})."
        )
        return 1

    _print_reader_connected(device)
    print(
        f"[{_timestamp_text()}] Watching for RFID taps. "
        "Place a card on the reader. Press Ctrl+C to stop."
    )
    if args.show_empty:
        print(
            f"[{_timestamp_text()}] Empty polls will also be shown every "
            f"{args.interval_ms} ms."
        )

    poll_count = 0
    last_uid: str | None = None
    try:
        while True:
            result = reader.poll()
            poll_count += 1
            if result.uid:
                is_new = not args.dedupe or result.uid != last_uid
                if is_new:
                    if args.beep:
                        play_scan_beep()
                    print(
                        f"[{_timestamp_text()}] CARD DETECTED "
                        f"UID={result.uid} status={result.status_label} targets={result.target_count}"
                    )
                    if args.show_hex:
                        print(f"Read hex: {result.read_hex}")
                        print(f"Payload hex: {result.payload_hex}")
                last_uid = result.uid
            else:
                if args.show_empty:
                    print(
                        f"[{_timestamp_text()}] No card detected "
                        f"(status={result.status_label}, targets={result.target_count})."
                    )
                last_uid = None

            if args.max_polls and poll_count >= args.max_polls:
                break
            time.sleep(max(args.interval_ms, 0) / 1000.0)
    except KeyboardInterrupt:
        print(f"[{_timestamp_text()}] Stopped by user.")
        return 0
    return 0


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read the NSCCN RFID reader directly from Command Prompt."
    )
    subparsers = parser.add_subparsers(dest="command")

    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument(
        "--vendor-id",
        type=_parse_hex_or_int,
        default=TARGET_VENDOR_ID,
        help="USB vendor ID in decimal or hex, e.g. 0x0416",
    )
    common_parser.add_argument(
        "--product-id",
        type=_parse_hex_or_int,
        default=TARGET_PRODUCT_ID,
        help="USB product ID in decimal or hex, e.g. 0xB030",
    )
    common_parser.add_argument(
        "--counter-start",
        type=_parse_hex_or_int,
        default=ACTIVE_SEQUENCE_START,
        help="PN53x active sequence counter start value.",
    )
    common_parser.add_argument(
        "--read-timeout-ms",
        type=int,
        default=300,
        help="Read timeout in milliseconds.",
    )
    common_parser.add_argument(
        "--write-timeout-ms",
        type=int,
        default=1000,
        help="Write timeout in milliseconds.",
    )
    common_parser.add_argument(
        "--beep",
        action="store_true",
        help="Play a beep when a card UID is detected.",
    )
    common_parser.add_argument(
        "--show-hex",
        action="store_true",
        help="Print the raw HID report and payload hex for debugging.",
    )

    status_parser = subparsers.add_parser(
        "status",
        parents=[common_parser],
        help="Show whether the reader is connected.",
    )
    status_parser.set_defaults(handler=_run_status_command)

    once_parser = subparsers.add_parser(
        "once",
        parents=[common_parser],
        help="Poll the reader one time and report whether a card was detected.",
    )
    once_parser.set_defaults(handler=_run_once_command)

    watch_parser = subparsers.add_parser(
        "watch",
        parents=[common_parser],
        help="Continuously watch for card taps and print UIDs in the console.",
    )
    watch_parser.add_argument(
        "--interval-ms",
        type=int,
        default=250,
        help="Delay between polls in milliseconds.",
    )
    watch_parser.add_argument(
        "--max-polls",
        type=int,
        default=0,
        help="Stop automatically after this many polls. 0 means run forever.",
    )
    watch_parser.add_argument(
        "--show-empty",
        action="store_true",
        help="Also print no-card poll results for debugging.",
    )
    watch_parser.add_argument(
        "--no-dedupe",
        dest="dedupe",
        action="store_false",
        help="Print repeated reads of the same UID without waiting for card removal.",
    )
    watch_parser.set_defaults(handler=_run_watch_command, dedupe=True)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        args = parser.parse_args(["watch"])
    try:
        return int(args.handler(args))
    except RFIDReaderError as exc:
        print(f"[{_timestamp_text()}] RFID reader error: {exc}")
        return 1
    except OSError as exc:
        print(f"[{_timestamp_text()}] Operating system error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
