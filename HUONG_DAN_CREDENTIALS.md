# Hướng dẫn lấy Google Drive API Credentials

## Bước 1: Tạo Google Cloud Project

1. Truy cập [Google Cloud Console](https://console.cloud.google.com/)
2. Đăng nhập với tài khoản Google của bạn
3. Click vào dropdown project ở trên cùng (hoặc tạo project mới)
4. Click "New Project"
5. Đặt tên project (ví dụ: "Drive Backup Tool")
6. Click "Create"

## Bước 2: Bật Google Drive API

1. Trong Google Cloud Console, vào menu ☰ > **APIs & Services** > **Library**
2. Tìm kiếm "Google Drive API"
3. Click vào "Google Drive API"
4. Click nút **ENABLE** để bật API

## Bước 3: Tạo OAuth 2.0 Credentials

1. Vào menu ☰ > **APIs & Services** > **Credentials**
2. Click **+ CREATE CREDENTIALS** ở trên cùng
3. Chọn **OAuth client ID**
4. Nếu chưa cấu hình OAuth consent screen:
   - Chọn **External** (hoặc Internal nếu dùng Google Workspace)
   - Click **CREATE**
   - Điền thông tin:
     - App name: "Drive Backup Tool"
     - User support email: Email của bạn
     - Developer contact: Email của bạn
   - Click **SAVE AND CONTINUE** qua các bước
   - Ở bước "Scopes", click **ADD OR REMOVE SCOPES**
   - Tìm và chọn: `.../auth/drive`
   - Click **UPDATE** > **SAVE AND CONTINUE**
   - Ở "Test users", thêm email của bạn
   - Click **SAVE AND CONTINUE** > **BACK TO DASHBOARD**

5. Quay lại **Credentials**:
   - Click **+ CREATE CREDENTIALS** > **OAuth client ID**
   - Application type: Chọn **Desktop app**
   - Name: "Drive Backup Tool Desktop"
   - Click **CREATE**

6. **Tải file credentials:**
   - Click vào icon download (⬇️) bên cạnh OAuth client vừa tạo
   - File sẽ được tải về với tên `client_secret_xxxxx.json`
   - **Đổi tên file thành `credentials.json`**
   - Đặt file vào thư mục dự án (cùng thư mục với `main.py`)

## Bước 4: Kiểm tra

Sau khi có file `credentials.json` trong thư mục dự án, bạn có thể chạy ứng dụng:

```bash
python main.py
```

Lần đầu tiên chạy, trình duyệt sẽ mở để bạn đăng nhập và cấp quyền. Sau đó token sẽ được lưu tự động.

## Lưu ý

- File `credentials.json` chứa thông tin nhạy cảm, **KHÔNG** chia sẻ công khai
- Nếu gặp lỗi "This app isn't verified", click **Advanced** > **Go to Drive Backup Tool (unsafe)** để tiếp tục
- Token sẽ được lưu trong file `token.pickle` (hoặc `token_source.pickle` và `token_dest.pickle` nếu dùng 2 tài khoản)
