# Hướng dẫn sử dụng Google Drive Backup Tool

## Cài đặt nhanh

1. **Cài đặt dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Lấy file credentials.json:**
   - Xem file `HUONG_DAN_CREDENTIALS.md` để biết cách lấy
   - Đặt file `credentials.json` vào thư mục dự án

3. **Chạy ứng dụng:**
   ```bash
   python main.py
   ```

## Sử dụng

### Bước 1: Xác thực tài khoản

1. Chọn chế độ:
   - **1 tài khoản**: Bỏ chọn "Sử dụng 2 tài khoản khác nhau"
   - **2 tài khoản**: Chọn "Sử dụng 2 tài khoản khác nhau"
     - Tài khoản nguồn: Email có quyền truy cập folder/file nguồn
     - Tài khoản đích: Email để backup dữ liệu vào

2. Click **"Xác thực tài khoản"**
   - Trình duyệt sẽ mở để đăng nhập
   - Lần đầu tiên: Chọn tài khoản và cấp quyền
   - Nếu dùng 2 tài khoản: Đăng nhập 2 lần

### Bước 2: Nhập folder đích

- Dán link folder Google Drive đích vào ô **"Link folder đích"**
- Ví dụ: `https://drive.google.com/drive/folders/1ABC...xyz`

### Bước 3: Nhập danh sách links cần backup

- Dán các link vào ô text lớn, **mỗi dòng một link**
- Hỗ trợ các loại:
  - **Video**: Link video Google Drive
  - **Folder**: Link folder Google Drive
  - **File**: Link file Google Drive bất kỳ

Ví dụ:
```
https://drive.google.com/file/d/1ABC...xyz/view
https://drive.google.com/drive/folders/1DEF...abc
https://drive.google.com/file/d/1GHI...mno/view
```

### Bước 4: Tùy chọn

- **Chặn tải xuống cho video**: 
  - Bật: Video sẽ được set chặn download (cần set thủ công trong Google Drive để hoàn toàn chặn)
  - Tắt: Video backup bình thường

### Bước 5: Bắt đầu backup

1. Click **"🚀 Bắt đầu Backup"**
2. Xem tiến độ trong phần "Tiến độ"
3. Xem kết quả trong các tab:
   - **✅ Thành công**: Danh sách file đã backup thành công
   - **❌ Thất bại**: Danh sách file thất bại với thông tin lỗi và vị trí

## Tính năng

### ✅ Giữ nguyên tên file
- Tất cả file backup sẽ giữ nguyên tên gốc

### ✅ Backup folder đệ quy
- Khi backup folder, tất cả file và folder con sẽ được backup
- Hiển thị đầy đủ đường dẫn file trong folder con

### ✅ Hiển thị vị trí file lỗi
- Nếu file trong folder con bị lỗi, sẽ hiển thị đường dẫn đầy đủ
- Ví dụ: `Folder1/Subfolder/File.mp4`

### ✅ Chặn tải video
- Video sẽ được set `copyRequiresWriterPermission`
- Để chặn download hoàn toàn, cần set thủ công trong Google Drive:
  1. Right-click video > Share
  2. Click Settings (⚙️)
  3. Bỏ chọn "Viewers and commenters can see the option to download, print, and copy"

## Xử lý lỗi

### Lỗi xác thực
- **"Không tìm thấy credentials.json"**: 
  - Kiểm tra file `credentials.json` có trong thư mục dự án không
  - Xem `HUONG_DAN_CREDENTIALS.md` để lấy file

### Lỗi quyền truy cập
- **"Không thể truy cập item"**:
  - Kiểm tra link có đúng không
  - Kiểm tra tài khoản nguồn có quyền truy cập không
  - Nếu dùng 2 tài khoản: Đảm bảo folder nguồn được **share** với tài khoản đích

### Lỗi folder đích
- **"Không thể truy cập folder đích"**:
  - Kiểm tra link folder đích có đúng không
  - Kiểm tra tài khoản đích có quyền truy cập folder đích không

## Lưu ý quan trọng

1. **Khi dùng 2 tài khoản khác nhau:**
   - Folder/file nguồn **PHẢI** được share với tài khoản đích
   - Ít nhất quyền "Viewer" hoặc "Editor"

2. **File đã tồn tại:**
   - File đã tồn tại sẽ được bỏ qua (không ghi đè)
   - Hiển thị trong danh sách thành công với status "Đã tồn tại"

3. **Backup folder lớn:**
   - Folder có nhiều file sẽ mất thời gian
   - Xem tiến độ trong phần "Tiến độ"
   - Kết quả sẽ hiển thị sau khi hoàn thành

4. **Token tự động lưu:**
   - Token xác thực được lưu tự động
   - Lần sau chạy không cần đăng nhập lại (trừ khi token hết hạn)

## Ví dụ sử dụng

### Backup nhiều video
```
https://drive.google.com/file/d/video1_id/view
https://drive.google.com/file/d/video2_id/view
https://drive.google.com/file/d/video3_id/view
```

### Backup folder và file
```
https://drive.google.com/drive/folders/folder_id
https://drive.google.com/file/d/file_id/view
```

### Backup hỗn hợp
```
https://drive.google.com/file/d/video1/view
https://drive.google.com/drive/folders/folder1
https://drive.google.com/file/d/document1/view
https://drive.google.com/drive/folders/folder2
```
