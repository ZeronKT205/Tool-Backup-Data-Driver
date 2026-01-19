# Google Drive Backup Tool

Công cụ backup files, folders, và videos từ Google Drive với giao diện đồ họa.

## Tính năng

- ✅ Backup nhiều links cùng lúc (mỗi dòng 1 link)
- ✅ Hỗ trợ backup: Video, Folder, File bình thường
- ✅ Hỗ trợ sử dụng 2 tài khoản khác nhau (tài khoản nguồn và tài khoản đích)
- ✅ Giữ nguyên tên file khi backup
- ✅ Chặn tải xuống cho video (tùy chọn)
- ✅ Hiển thị tiến độ real-time
- ✅ Hiển thị danh sách file thành công và thất bại
- ✅ Hiển thị vị trí file trong folder con khi có lỗi

## Cài đặt

### 1. Cài đặt Python dependencies

```bash
pip install -r requirements.txt
```

### 2. Tạo Google Cloud Project và lấy credentials

1. Truy cập [Google Cloud Console](https://console.cloud.google.com/)
2. Tạo project mới hoặc chọn project hiện có
3. Bật Google Drive API:
   - Vào "APIs & Services" > "Library"
   - Tìm "Google Drive API" và bật
4. Tạo OAuth 2.0 credentials:
   - Vào "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Chọn "Desktop app"
   - Tải file credentials.json về
5. Đặt file `credentials.json` vào thư mục dự án

## Sử dụng

### Chạy ứng dụng

```bash
python main.py
```

### Hướng dẫn sử dụng

1. **Thiết lập tài khoản:**
   - Nếu chỉ dùng 1 tài khoản: Bỏ chọn "Sử dụng 2 tài khoản khác nhau"
   - Nếu dùng 2 tài khoản: Chọn "Sử dụng 2 tài khoản khác nhau"
   - Click "Xác thực tài khoản" và đăng nhập

2. **Nhập folder đích:**
   - Dán link folder Google Drive đích vào ô "Link folder đích"

3. **Nhập danh sách links cần backup:**
   - Dán các link cần backup vào ô text (mỗi dòng 1 link)
   - Hỗ trợ: Video, Folder, File bình thường

4. **Tùy chọn:**
   - Chọn "Chặn tải xuống cho video" nếu muốn chặn download video

5. **Bắt đầu backup:**
   - Click "🚀 Bắt đầu Backup"
   - Xem tiến độ và kết quả trong các tab

### Lưu ý quan trọng

- **Khi sử dụng 2 tài khoản khác nhau:** Folder nguồn cần được **share** với tài khoản đích (ít nhất quyền Viewer)
- Tên file sẽ được giữ nguyên khi backup
- Video sẽ được chặn tải xuống nếu bật tùy chọn
- File đã tồn tại sẽ được bỏ qua (không ghi đè)

## Cấu trúc dự án

```
TOOL_BACKUP/
├── main.py              # File chính với GUI
├── drive_backup.py      # Logic xử lý backup
├── requirements.txt     # Dependencies
├── README.md           # Hướng dẫn
├── credentials.json    # Google OAuth credentials (cần tạo)
├── token.pickle        # Token xác thực (tự động tạo)
├── token_source.pickle # Token tài khoản nguồn (nếu dùng 2 tài khoản)
└── token_dest.pickle   # Token tài khoản đích (nếu dùng 2 tài khoản)
```

## Xử lý lỗi

- **Lỗi xác thực:** Kiểm tra file `credentials.json` có đúng không
- **Lỗi quyền truy cập:** Đảm bảo folder nguồn được share với tài khoản đích
- **Lỗi không tìm thấy file:** Kiểm tra link có đúng không

## License

MIT License
