// Opens a document with the program Windows uses for its kind.
#include <stdint.h>
#ifdef _WIN32
#include <windows.h>
#include <objbase.h>
#include <shellapi.h>

int32_t bloodscent_open_document(const uint8_t *path, uint64_t len) {
    static WCHAR wide[32768];
    if (len == 0 || len > 100000) return 1;
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, (const char *)path, (int)len, wide, 32767);
    if (n <= 0) return 1;
    wide[n] = 0;
    HRESULT hr = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE);
    // Waits for the hand-over, because this process ends right after.
    SHELLEXECUTEINFOW info = {.cbSize = sizeof info, .fMask = SEE_MASK_NOASYNC, .lpFile = wide, .nShow = SW_SHOWNORMAL};
    BOOL ok = ShellExecuteExW(&info);
    if (SUCCEEDED(hr)) CoUninitialize();
    return ok ? 0 : 1;
}
#else
int32_t bloodscent_open_document(const uint8_t *path, uint64_t len) {
    (void)path;
    (void)len;
    return 1;
}
#endif
