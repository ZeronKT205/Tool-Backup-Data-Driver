"""
Google Drive Backup Tool - Core Logic
Xử lý backup files, folders, videos từ Google Drive
"""
import os
import time
import re
import sys
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.http import MediaFileUpload
import pickle
from typing import List, Dict, Tuple, Optional, Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


class DriveBackup:
    """Class xử lý backup Google Drive"""
    
    SCOPES = ['https://www.googleapis.com/auth/drive']
    
    def __init__(self, progress_callback: Optional[Callable] = None):
        """
        Khởi tạo DriveBackup
        
        Args:
            progress_callback: Hàm callback để cập nhật tiến độ (file_name, status, message)
        """
        self.progress_callback = progress_callback
        self._total_size = 0
        self._limit_size = 0
        self.excluded_strings = []
        self._start_time = None
        self._progress_counter = 0
        self._total_files = 0
        self.successful_files = []  # Danh sách file backup thành công
        self.failed_files = []  # Danh sách file backup thất bại với thông tin chi tiết
        
    def authenticate(self, account_name="đích", credentials_path="credentials.json", token_path="token.pickle"):
        """
        Xác thực Google Drive API
        
        Args:
            account_name: Tên tài khoản (để hiển thị)
            credentials_path: Đường dẫn file credentials.json
            token_path: Đường dẫn file token.pickle
            
        Returns:
            Service object của Google Drive API
        """
        creds = None
        
        # Kiểm tra token đã lưu
        if os.path.exists(token_path):
            with open(token_path, 'rb') as token:
                creds = pickle.load(token)
        
        # Nếu không có credentials hợp lệ, yêu cầu đăng nhập
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(credentials_path):
                    raise FileNotFoundError(
                        f"Không tìm thấy file {credentials_path}.\n"
                        "Vui lòng tải file credentials.json từ Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(credentials_path, self.SCOPES)
                creds = flow.run_local_server(port=0)
            
            # Lưu credentials cho lần sau
            with open(token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        return build('drive', 'v3', credentials=creds)
    
    def extract_id_from_url(self, url: str) -> Optional[str]:
        """
        Trích xuất file/folder ID từ Google Drive URL
        
        Args:
            url: URL của Google Drive
            
        Returns:
            File/Folder ID hoặc None
        """
        # Hỗ trợ nhiều định dạng URL
        patterns = [
            r'/file/d/([-\w]{25,})',  # /file/d/ID
            r'/folders/([-\w]{25,})',  # /folders/ID
            r'id=([-\w]{25,})',  # ?id=ID
            r'[-\w]{25,}',  # Chỉ ID
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1) if len(match.groups()) > 0 else match.group(0)
        
        return None
    
    def get_file_info(self, service, file_id: str) -> Optional[Dict]:
        """
        Lấy thông tin file/folder
        
        Args:
            service: Google Drive service
            file_id: ID của file/folder
            
        Returns:
            Dict chứa thông tin file hoặc None
        """
        try:
            file_info = service.files().get(
                fileId=file_id,
                fields='id, name, mimeType, size, videoMediaMetadata',
                supportsAllDrives=True
            ).execute()
            return file_info
        except Exception as e:
            return None
    
    def check_if_exists(self, service, parent_id: str, name: str) -> str:
        """
        Kiểm tra file/folder đã tồn tại chưa (cải thiện với escape đúng cách)
        
        Args:
            service: Google Drive service
            parent_id: ID folder cha
            name: Tên file/folder
            
        Returns:
            ID của file/folder nếu tồn tại, "" nếu không
        """
        try:
            # Escape đúng cách cho query
            safe_name = name.replace("\\", "\\\\").replace("'", "\\'")
            query = f"'{parent_id}' in parents and name = '{safe_name}' and trashed=false"
            result = service.files().list(
                q=query,
                fields='files(id, name, size)',
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            if result['files']:
                return result['files'][0]['id']
            return ""
        except Exception as e:
            # Nếu query lỗi, thử cách khác
            try:
                # List tất cả files và tìm bằng tên
                result = service.files().list(
                    q=f"'{parent_id}' in parents and trashed=false",
                    fields='files(id, name)',
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True
                ).execute()
                for file in result.get('files', []):
                    if file['name'] == name:
                        return file['id']
            except:
                pass
            return ""
    
    def create_folder(self, service, parent_id: str, folder_name: str) -> str:
        """
        Tạo folder mới
        
        Args:
            service: Google Drive service
            parent_id: ID folder cha
            folder_name: Tên folder
            
        Returns:
            ID của folder vừa tạo hoặc folder đã tồn tại
        """
        existing = self.check_if_exists(service, parent_id, folder_name)
        if existing:
            return existing
        
        try:
            body = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder',
                'parents': [parent_id]
            }
            folder = service.files().create(
                body=body,
                fields='id',
                supportsAllDrives=True
            ).execute()
            return folder['id']
        except Exception as e:
            return ""
    
    def get_all_files_from_folder(self, service, folder_id: str, path: str = "") -> List[Dict]:
        """
        Lấy tất cả files từ folder (đệ quy)
        
        Args:
            service: Google Drive service
            folder_id: ID folder
            path: Đường dẫn hiện tại (để tracking vị trí)
            
        Returns:
            List các file với thông tin và path
        """
        files = []
        token = None
        
        while True:
            try:
                query = f"'{folder_id}' in parents and trashed = false"
                if self.excluded_strings:
                    exclude_conditions = " and ".join([f"not name contains '{s}'" for s in self.excluded_strings])
                    query += f" and ({exclude_conditions})"
                
                res = service.files().list(
                    q=query,
                    fields='nextPageToken, files(id, name, mimeType, size, videoMediaMetadata)',
                    pageToken=token,
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True
                ).execute()
                
                items = res.get('files', [])
                
                for item in items:
                    item['path'] = f"{path}/{item['name']}" if path else item['name']
                    files.append(item)
                    
                    # Nếu là folder, đệ quy lấy files bên trong
                    if item['mimeType'] == 'application/vnd.google-apps.folder':
                        sub_files = self.get_all_files_from_folder(
                            service, 
                            item['id'], 
                            item['path']
                        )
                        files.extend(sub_files)
                
                token = res.get('nextPageToken')
                if not token:
                    break
                    
            except Exception as e:
                print(f"Error listing folder {folder_id}: {e}")
                break
        
        return files
    
    def set_download_restricted(self, service, file_id: str) -> bool:
        """
        Chặn tải xuống cho file (chủ yếu cho video)
        
        Note: Google Drive API không có trực tiếp tùy chọn chặn download.
        Chúng ta sẽ set các thuộc tính để hạn chế:
        - copyRequiresWriterPermission: Yêu cầu quyền writer để copy
        - viewersCanCopyContent: False (nếu có)
        
        Args:
            service: Google Drive service
            file_id: ID của file
            
        Returns:
            True nếu thành công, False nếu thất bại
        """
        try:
            # Lấy thông tin file hiện tại
            file_metadata = service.files().get(
                fileId=file_id,
                fields='capabilities',
                supportsAllDrives=True
            ).execute()
            
            # Cập nhật file với các thuộc tính hạn chế
            update_body = {
                'copyRequiresWriterPermission': True,
            }
            
            # Thử cập nhật
            service.files().update(
                fileId=file_id,
                body=update_body,
                supportsAllDrives=True
            ).execute()
            
            # Note: Để chặn download hoàn toàn, cần:
            # 1. Vào Google Drive web interface
            # 2. Right-click file > Share > Settings
            # 3. Bỏ chọn "Viewers and commenters can see the option to download, print, and copy"
            # Hoặc sử dụng Google Apps Script
            
            return True
        except Exception as e:
            # Nếu không thể set, vẫn trả về True để không block quá trình backup
            # User có thể set thủ công sau
            print(f"Warning: Không thể set chặn tải cho file {file_id}: {e}")
            return False
    
    def copy_file(self, source_service, dest_service, dest_id: str, file_info: Dict, 
                  file_path: str = "", restrict_download: bool = False) -> Tuple[bool, str]:
        """
        Copy file từ source sang destination
        
        Args:
            source_service: Service của tài khoản nguồn
            dest_service: Service của tài khoản đích
            dest_id: ID folder đích
            file_info: Thông tin file
            file_path: Đường dẫn file (để hiển thị)
            restrict_download: Có chặn tải xuống không (cho video)
            
        Returns:
            Tuple (success: bool, message: str)
        """
        file_name = file_info['name']
        file_id = file_info['id']
        mime_type = file_info.get('mimeType', '')
        
        # Kiểm tra file đã tồn tại chưa
        if self.check_if_exists(dest_service, dest_id, file_name):
            message = f"Đã tồn tại: {file_path or file_name}"
            self.successful_files.append({
                'name': file_name,
                'path': file_path,
                'status': 'exists',
                'message': message
            })
            if self.progress_callback:
                self.progress_callback(file_name, 'exists', message)
            return True, message
        
        try:
            start = time.time()
            
            # Copy file - giữ nguyên tên
            # Khi dùng 2 tài khoản khác nhau, có 2 cách:
            # 1. File được share với tài khoản đích -> dùng dest_service
            # 2. File chỉ share với tài khoản nguồn -> dùng source_service (yêu cầu: folder đích share với tài khoản nguồn)
            copied_file = None
            copied_file_id = None
            used_source_service = False
            
            # Thử 1: Dùng dest_service (nếu file được share với tài khoản đích)
            try:
                copied_file = dest_service.files().copy(
                    body={'parents': [dest_id], 'name': file_name},
                    fileId=file_id,
                    supportsAllDrives=True
                ).execute()
                copied_file_id = copied_file['id']
            except Exception as dest_error:
                # Nếu lỗi "File not found", thử dùng source_service
                # (yêu cầu: folder đích phải được share với tài khoản nguồn với quyền Editor)
                error_str = str(dest_error).lower()
                if ('not found' in error_str or '404' in error_str) and source_service != dest_service:
                    # Thử dùng source_service để copy
                    # Điều kiện: folder đích phải được share với tài khoản nguồn
                    try:
                        copied_file = source_service.files().copy(
                            body={'parents': [dest_id], 'name': file_name},
                            fileId=file_id,
                            supportsAllDrives=True
                        ).execute()
                        copied_file_id = copied_file['id']
                        used_source_service = True
                    except Exception as source_error:
                        # Cả 2 cách đều lỗi
                        source_error_str = str(source_error).lower()
                        if 'not found' in source_error_str or '404' in source_error_str:
                            raise Exception(
                                f"File không được tìm thấy. "
                                f"Vui lòng share file với tài khoản đích HOẶC share folder đích với tài khoản nguồn (quyền Editor). "
                                f"Lỗi chi tiết: {str(source_error)[:150]}"
                            )
                        elif 'permission' in source_error_str or '403' in source_error_str:
                            raise Exception(
                                f"Không có quyền copy vào folder đích. "
                                f"Vui lòng share folder đích với tài khoản nguồn và cấp quyền Editor. "
                                f"Lỗi chi tiết: {str(source_error)[:150]}"
                            )
                        else:
                            raise Exception(
                                f"Không thể copy file. "
                                f"Lỗi khi dùng tài khoản đích: {str(dest_error)[:100]}. "
                                f"Lỗi khi dùng tài khoản nguồn: {str(source_error)[:100]}"
                            )
                else:
                    # Lỗi khác hoặc cùng 1 tài khoản
                    raise dest_error
            
            if not copied_file_id:
                raise Exception("Không thể copy file: Không nhận được file ID")
            
            elapsed = time.time() - start
            size = int(file_info.get('size', 0)) / (1024 * 1024)  # MB
            self._total_size += size
            self._progress_counter += 1
            
            # Tạo message
            message = f"✅ Đã copy: {file_path or file_name} ({size:.2f} MB)"
            
            # Nếu là video và cần chặn tải
            # Dùng service tương ứng với service đã copy file
            service_for_restrict = source_service if used_source_service else dest_service
            if restrict_download and 'video' in mime_type.lower():
                restricted = self.set_download_restricted(service_for_restrict, copied_file_id)
                if not restricted:
                    message += " (Lưu ý: Cần set chặn tải thủ công trong Google Drive)"
            
            self.successful_files.append({
                'name': file_name,
                'path': file_path,
                'status': 'copied',
                'size_mb': size,
                'message': message
            })
            
            if self.progress_callback:
                self.progress_callback(file_name, 'success', message)
            
            return True, message
            
        except Exception as e:
            error_msg = str(e)
            
            # Cải thiện thông báo lỗi cho trường hợp dùng 2 tài khoản
            if source_service != dest_service:
                if 'not found' in error_msg.lower() or '404' in error_msg.lower():
                    error_msg = (
                        f"File không được tìm thấy bởi tài khoản đích. "
                        f"Vui lòng share file/folder nguồn với tài khoản đích (ít nhất quyền Viewer). "
                        f"Chi tiết: {error_msg[:200]}"
                    )
                elif 'permission' in error_msg.lower() or '403' in error_msg.lower():
                    error_msg = (
                        f"Không có quyền truy cập. "
                        f"Vui lòng share file/folder nguồn với tài khoản đích, "
                        f"hoặc share folder đích với tài khoản nguồn. "
                        f"Chi tiết: {error_msg[:200]}"
                    )
            
            message = f"❌ Lỗi: {file_path or file_name} - {error_msg}"
            self.failed_files.append({
                'name': file_name,
                'path': file_path,
                'error': error_msg,
                'link': f"https://drive.google.com/file/d/{file_id}/view" if file_id else ""
            })
            
            if self.progress_callback:
                self.progress_callback(file_name, 'error', message)
            
            return False, message
    
    def backup_item(self, source_service, dest_service, dest_folder_id: str, 
                   item_url: str, restrict_video_download: bool = True) -> Tuple[bool, str]:
        """
        Backup một item (file, folder, video) từ URL
        
        Args:
            source_service: Service tài khoản nguồn
            dest_service: Service tài khoản đích
            dest_folder_id: ID folder đích
            item_url: URL của item cần backup
            restrict_video_download: Có chặn tải video không
            
        Returns:
            Tuple (success: bool, message: str)
        """
        item_id = self.extract_id_from_url(item_url)
        if not item_id:
            error_msg = f"Không thể trích xuất ID từ URL"
            self.failed_files.append({
                'name': 'Unknown',
                'path': '',
                'error': error_msg,
                'link': item_url
            })
            return False, f"❌ {error_msg}: {item_url}"
        
        # Lấy thông tin item
        item_info = self.get_file_info(source_service, item_id)
        if not item_info:
            error_msg = f"Không thể truy cập item (có thể do thiếu quyền hoặc link không hợp lệ)"
            self.failed_files.append({
                'name': 'Unknown',
                'path': '',
                'error': error_msg,
                'link': item_url
            })
            return False, f"❌ {error_msg}: {item_url}"
        
        item_name = item_info['name']
        mime_type = item_info.get('mimeType', '')
        
        # Kiểm tra là folder hay file
        if mime_type == 'application/vnd.google-apps.folder':
            # Backup folder
            return self.backup_folder(source_service, dest_service, dest_folder_id, item_id, item_name)
        else:
            # Backup file (bao gồm video)
            is_video = 'video' in mime_type.lower()
            restrict = restrict_video_download and is_video
            
            success, message = self.copy_file(
                source_service, dest_service, dest_folder_id, 
                item_info, item_name, restrict
            )
            return success, message
    
    def backup_folder(self, source_service, dest_service, dest_folder_id: str, 
                     folder_id: str, folder_name: str) -> Tuple[bool, str]:
        """
        Backup toàn bộ folder (đệ quy, giữ nguyên cấu trúc)
        
        Args:
            source_service: Service tài khoản nguồn
            dest_service: Service tài khoản đích
            dest_folder_id: ID folder đích
            folder_id: ID folder nguồn
            folder_name: Tên folder
            
        Returns:
            Tuple (success: bool, message: str)
        """
        try:
            # Tạo folder đích
            new_folder_id = self.create_folder(dest_service, dest_folder_id, folder_name)
            if not new_folder_id:
                return False, f"❌ Không thể tạo folder: {folder_name}"
            
            # Backup folder đệ quy
            return self._backup_folder_recursive(
                source_service, dest_service, folder_id, new_folder_id, folder_name
            )
            
        except Exception as e:
            return False, f"❌ Lỗi backup folder {folder_name}: {str(e)}"
    
    def _backup_folder_recursive(self, source_service, dest_service, 
                                 source_folder_id: str, dest_folder_id: str, 
                                 current_path: str = "") -> Tuple[bool, str]:
        """
        Backup folder đệ quy, giữ nguyên cấu trúc folder con
        
        Args:
            source_service: Service tài khoản nguồn
            dest_service: Service tài khoản đích
            source_folder_id: ID folder nguồn
            dest_folder_id: ID folder đích
            current_path: Đường dẫn hiện tại (để tracking)
            
        Returns:
            Tuple (success: bool, message: str)
        """
        try:
            token = None
            total_items = 0
            success_count = 0
            failed_count = 0
            
            while True:
                try:
                    query = f"'{source_folder_id}' in parents and trashed = false"
                    if self.excluded_strings:
                        exclude_conditions = " and ".join([f"not name contains '{s}'" for s in self.excluded_strings])
                        query += f" and ({exclude_conditions})"
                    
                    res = source_service.files().list(
                        q=query,
                        fields='nextPageToken, files(id, name, mimeType, size, videoMediaMetadata)',
                        pageToken=token,
                        supportsAllDrives=True,
                        includeItemsFromAllDrives=True
                    ).execute()
                    
                    items = res.get('files', [])
                    
                    for item in items:
                        item_name = item['name']
                        item_id = item['id']
                        mime_type = item.get('mimeType', '')
                        item_path = f"{current_path}/{item_name}" if current_path else item_name
                        
                        total_items += 1
                        
                        # Nếu là folder, đệ quy backup
                        if mime_type == 'application/vnd.google-apps.folder':
                            # Tạo folder con trong đích
                            sub_folder_id = self.create_folder(dest_service, dest_folder_id, item_name)
                            if sub_folder_id:
                                # Backup folder con đệ quy
                                sub_success, sub_msg = self._backup_folder_recursive(
                                    source_service, dest_service,
                                    item_id, sub_folder_id, item_path
                                )
                                if sub_success:
                                    success_count += 1
                                    if self.progress_callback:
                                        self.progress_callback(item_name, 'success', f"✅ Folder: {item_path}")
                                else:
                                    failed_count += 1
                                    if self.progress_callback:
                                        self.progress_callback(item_name, 'error', f"❌ Lỗi folder: {item_path}")
                            else:
                                failed_count += 1
                                error_msg = f"Không thể tạo folder con"
                                self.failed_files.append({
                                    'name': item_name,
                                    'path': item_path,
                                    'error': error_msg,
                                    'link': f"https://drive.google.com/drive/folders/{item_id}"
                                })
                                if self.progress_callback:
                                    self.progress_callback(item_name, 'error', f"❌ {error_msg}: {item_path}")
                        else:
                            # Copy file trực tiếp trong folder hiện tại
                            is_video = 'video' in mime_type.lower()
                            restrict = is_video  # Chặn tải cho video
                            
                            success, msg = self.copy_file(
                                source_service, dest_service, dest_folder_id,
                                item, item_path, restrict
                            )
                            if success:
                                success_count += 1
                            else:
                                failed_count += 1
                    
                    token = res.get('nextPageToken')
                    if not token:
                        break
                        
                except Exception as e:
                    error_msg = f"Lỗi khi list folder: {str(e)}"
                    print(f"Error: {error_msg}")
                    if self.progress_callback:
                        self.progress_callback("Folder", 'error', f"❌ {error_msg}")
                    failed_count += 1
                    break
            
            if total_items == 0:
                return True, f"✅ Folder rỗng: {current_path or 'root'}"
            
            # Trả về kết quả (không hiển thị message chi tiết ở đây vì đã hiển thị trong quá trình backup)
            if failed_count > 0:
                return True, f"✅ Đã backup: {current_path or 'root'} ({success_count}/{total_items} items, {failed_count} lỗi)"
            else:
                return True, f"✅ Đã backup: {current_path or 'root'} ({success_count}/{total_items} items)"
            
        except Exception as e:
            error_msg = f"Lỗi backup folder {current_path}: {str(e)}"
            return False, f"❌ {error_msg}"
    
    def backup_multiple_items(self, source_service, dest_service, dest_folder_id: str,
                             item_urls: List[str], restrict_video_download: bool = True) -> Dict:
        """
        Backup nhiều items từ danh sách URLs
        
        Args:
            source_service: Service tài khoản nguồn
            dest_service: Service tài khoản đích
            dest_folder_id: ID folder đích
            item_urls: Danh sách URLs cần backup
            restrict_video_download: Có chặn tải video không
            
        Returns:
            Dict chứa kết quả backup
        """
        self._start_time = time.time()
        self.successful_files = []
        self.failed_files = []
        self._progress_counter = 0
        self._total_size = 0
        
        total_items = len(item_urls)
        
        for idx, url in enumerate(item_urls, 1):
            url = url.strip()
            if not url:
                continue
            
            if self.progress_callback:
                self.progress_callback(
                    f"Item {idx}/{total_items}",
                    'processing',
                    f"Đang xử lý: {url[:50]}..."
                )
            
            success, message = self.backup_item(
                source_service, dest_service, dest_folder_id,
                url, restrict_video_download
            )
        
        elapsed = time.time() - self._start_time
        
        return {
            'total_items': total_items,
            'successful': len(self.successful_files),
            'failed': len(self.failed_files),
            'total_size_gb': self._total_size / 1024,
            'elapsed_time': elapsed,
            'successful_files': self.successful_files,
            'failed_files': self.failed_files
        }
    
    def get_or_create_folder_path(self, service, root_folder_id: str, folder_path: str) -> str:
        """
        Tạo hoặc lấy folder theo đường dẫn (tạo cấu trúc folder nếu chưa có)
        
        Args:
            service: Google Drive service
            root_folder_id: ID folder gốc
            folder_path: Đường dẫn folder (ví dụ: "Folder1/Subfolder1/Subfolder2")
            
        Returns:
            ID của folder cuối cùng trong đường dẫn
        """
        if not folder_path or folder_path == "/":
            return root_folder_id
        
        # Tách đường dẫn thành các phần
        parts = [p for p in folder_path.split('/') if p.strip()]
        current_id = root_folder_id
        
        for folder_name in parts:
            # Kiểm tra folder đã tồn tại chưa
            existing_id = self.check_if_exists(service, current_id, folder_name)
            if existing_id:
                current_id = existing_id
            else:
                # Tạo folder mới
                new_folder_id = self.create_folder(service, current_id, folder_name)
                if not new_folder_id:
                    raise Exception(f"Không thể tạo folder: {folder_name}")
                current_id = new_folder_id
        
        return current_id
    
    def upload_local_file(self, service, dest_folder_id: str, local_file_path: str, 
                         drive_path: str = "", restrict_download: bool = False,
                         max_workers: int = 4) -> Tuple[bool, str]:
        """
        Upload file từ máy local lên Google Drive
        
        Args:
            service: Google Drive service
            dest_folder_id: ID folder đích gốc
            local_file_path: Đường dẫn file trên máy
            drive_path: Đường dẫn folder trên Drive (ví dụ: "Folder1/Subfolder1")
            restrict_download: Có chặn tải xuống không (cho video)
            max_workers: Số luồng tối đa (không dùng ở đây, để tương lai)
            
        Returns:
            Tuple (success: bool, message: str)
        """
        try:
            file_path = Path(local_file_path)
            if not file_path.exists():
                return False, f"❌ File không tồn tại: {local_file_path}"
            
            file_name = file_path.name
            file_size = file_path.stat().st_size
            
            # Xác định folder đích
            if drive_path:
                target_folder_id = self.get_or_create_folder_path(service, dest_folder_id, drive_path)
            else:
                target_folder_id = dest_folder_id
            
            # Kiểm tra file đã tồn tại chưa
            existing_id = self.check_if_exists(service, target_folder_id, file_name)
            if existing_id:
                message = f"Đã tồn tại: {drive_path}/{file_name}" if drive_path else f"Đã tồn tại: {file_name}"
                self.successful_files.append({
                    'name': file_name,
                    'path': drive_path,
                    'status': 'exists',
                    'message': message
                })
                if self.progress_callback:
                    self.progress_callback(file_name, 'exists', message)
                return True, message
            
            # Xác định MIME type
            mime_type = self._get_mime_type(file_path)
            is_video = 'video' in mime_type.lower()
            
            # Upload file
            start = time.time()
            file_metadata = {
                'name': file_name,
                'parents': [target_folder_id]
            }
            
            media = MediaFileUpload(
                local_file_path,
                mimetype=mime_type,
                resumable=True
            )
            
            uploaded_file = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id',
                supportsAllDrives=True
            ).execute()
            
            uploaded_file_id = uploaded_file['id']
            
            elapsed = time.time() - start
            size_mb = file_size / (1024 * 1024)
            self._total_size += size_mb
            self._progress_counter += 1
            
            # Chặn tải cho video nếu cần
            if restrict_download and is_video:
                self.set_download_restricted(service, uploaded_file_id)
            
            message = f"✅ Đã upload: {drive_path}/{file_name}" if drive_path else f"✅ Đã upload: {file_name}"
            message += f" ({size_mb:.2f} MB)"
            
            self.successful_files.append({
                'name': file_name,
                'path': drive_path,
                'status': 'uploaded',
                'size_mb': size_mb,
                'message': message
            })
            
            if self.progress_callback:
                self.progress_callback(file_name, 'success', message)
            
            return True, message
            
        except Exception as e:
            error_msg = str(e)
            message = f"❌ Lỗi upload: {file_path.name if 'file_path' in locals() else 'unknown'} - {error_msg}"
            self.failed_files.append({
                'name': file_path.name if 'file_path' in locals() else 'unknown',
                'path': drive_path,
                'error': error_msg,
                'link': ''
            })
            if self.progress_callback:
                self.progress_callback(file_path.name if 'file_path' in locals() else 'unknown', 'error', message)
            return False, message
    
    def _get_mime_type(self, file_path: Path) -> str:
        """Xác định MIME type từ extension"""
        ext = file_path.suffix.lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.xls': 'application/vnd.ms-excel',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.ppt': 'application/vnd.ms-powerpoint',
            '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            '.mp4': 'video/mp4',
            '.avi': 'video/x-msvideo',
            '.mov': 'video/quicktime',
            '.mkv': 'video/x-matroska',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.zip': 'application/zip',
            '.rar': 'application/x-rar-compressed',
            '.txt': 'text/plain',
        }
        return mime_types.get(ext, 'application/octet-stream')
    
    def upload_local_files_from_folder(self, service, dest_folder_id: str, local_folder_path: str,
                                      failed_files_list: List[Dict] = None, restrict_video_download: bool = True,
                                      max_workers: int = 4) -> Dict:
        """
        Upload nhiều files từ folder local lên Google Drive với đa luồng
        
        Args:
            service: Google Drive service
            dest_folder_id: ID folder đích gốc
            local_folder_path: Đường dẫn folder chứa files trên máy
            failed_files_list: Danh sách file đã lỗi (để map path), nếu None thì upload vào root
            restrict_video_download: Có chặn tải video không
            max_workers: Số luồng tối đa
            
        Returns:
            Dict chứa kết quả upload
        """
        self._start_time = time.time()
        self.successful_files = []
        self.failed_files = []
        self._progress_counter = 0
        self._total_size = 0
        
        local_folder = Path(local_folder_path)
        if not local_folder.exists() or not local_folder.is_dir():
            return {
                'total_files': 0,
                'successful': 0,
                'failed': 0,
                'total_size_gb': 0,
                'elapsed_time': 0,
                'successful_files': [],
                'failed_files': []
            }
        
        # Tạo mapping từ tên file sang path trên Drive
        file_path_map = {}
        if failed_files_list:
            for failed_file in failed_files_list:
                file_name = failed_file.get('name', '')
                file_path = failed_file.get('path', '')
                # Lấy folder path (bỏ tên file)
                if '/' in file_path:
                    folder_path = '/'.join(file_path.split('/')[:-1])
                else:
                    folder_path = ''
                file_path_map[file_name] = folder_path
        
        # Lấy tất cả files trong folder
        all_files = []
        for file_path in local_folder.rglob('*'):
            if file_path.is_file():
                file_name = file_path.name
                drive_path = file_path_map.get(file_name, '')
                all_files.append((str(file_path), drive_path))
        
        total_files = len(all_files)
        self._total_files = total_files
        
        # Upload với đa luồng
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for local_file_path, drive_path in all_files:
                future = executor.submit(
                    self.upload_local_file,
                    service,
                    dest_folder_id,
                    local_file_path,
                    drive_path,
                    restrict_video_download
                )
                futures.append(future)
            
            # Chờ tất cả hoàn thành
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as e:
                    if self.progress_callback:
                        self.progress_callback("Upload", 'error', f"Lỗi: {str(e)}")
        
        elapsed = time.time() - self._start_time
        
        return {
            'total_files': total_files,
            'successful': len(self.successful_files),
            'failed': len(self.failed_files),
            'total_size_gb': self._total_size / 1024,
            'elapsed_time': elapsed,
            'successful_files': self.successful_files,
            'failed_files': self.failed_files
        }