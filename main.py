"""
Google Drive Backup Tool - GUI Application
Ứng dụng backup files, folders, videos từ Google Drive với giao diện đồ họa
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
from drive_backup import DriveBackup
import os
from pathlib import Path
from typing import List, Dict


class BackupApp:
    """Ứng dụng GUI cho Google Drive Backup Tool"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Google Drive Backup Tool")
        self.root.geometry("1000x800")
        self.root.resizable(True, True)
        
        # Biến
        self.source_service = None
        self.dest_service = None
        self.is_backing_up = False
        
        # Tạo giao diện
        self.create_widgets()
        
    def create_widgets(self):
        """Tạo các widget cho giao diện"""
        
        # Frame chính
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Cấu hình grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        main_frame.rowconfigure(7, weight=1)
        
        # === PHẦN 1: THIẾT LẬP TÀI KHOẢN ===
        account_frame = ttk.LabelFrame(main_frame, text="Thiết lập tài khoản", padding="10")
        account_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        # Checkbox sử dụng 2 tài khoản
        self.use_different_accounts = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            account_frame,
            text="Sử dụng 2 tài khoản khác nhau (tài khoản nguồn và tài khoản đích)",
            variable=self.use_different_accounts
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # Thông tin
        info_label = ttk.Label(
            account_frame,
            text="⚠️ Lưu ý: Nếu bật tùy chọn này, bạn sẽ đăng nhập 2 lần.\n"
                 "Có 2 cách để backup:\n"
                 "1. Share file/folder nguồn với tài khoản đích (quyền Viewer trở lên)\n"
                 "2. Share folder ĐÍCH với tài khoản NGUỒN (quyền Editor) - file nguồn chỉ cần share với tài khoản nguồn",
            foreground="orange",
            font=("Arial", 9),
            justify=tk.LEFT
        )
        info_label.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=5)
        
        # Button xác thực
        ttk.Button(
            account_frame,
            text="Xác thực tài khoản",
            command=self.authenticate_accounts
        ).grid(row=2, column=0, pady=10)
        
        self.auth_status_label = ttk.Label(
            account_frame,
            text="Chưa xác thực",
            foreground="red"
        )
        self.auth_status_label.grid(row=2, column=1, sticky=tk.W, padx=10)
        
        # === PHẦN 2: FOLDER ĐÍCH ===
        dest_frame = ttk.LabelFrame(main_frame, text="Folder đích", padding="10")
        dest_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        dest_frame.columnconfigure(1, weight=1)
        
        ttk.Label(dest_frame, text="Link folder đích:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.dest_folder_entry = ttk.Entry(dest_frame, width=60)
        self.dest_folder_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        
        # === PHẦN 3: DANH SÁCH LINKS CẦN BACKUP ===
        links_frame = ttk.LabelFrame(main_frame, text="Danh sách links cần backup (mỗi dòng 1 link)", padding="10")
        links_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        links_frame.columnconfigure(0, weight=1)
        links_frame.rowconfigure(0, weight=1)
        
        self.links_text = scrolledtext.ScrolledText(links_frame, height=10, wrap=tk.WORD)
        self.links_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Hướng dẫn
        help_text = "Hỗ trợ: Video, Folder, File bình thường\nMỗi dòng một link Google Drive"
        ttk.Label(links_frame, text=help_text, font=("Arial", 8), foreground="gray").grid(
            row=1, column=0, sticky=tk.W, pady=5
        )
        
        # === PHẦN 4: TÙY CHỌN ===
        options_frame = ttk.LabelFrame(main_frame, text="Tùy chọn", padding="10")
        options_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.restrict_video = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Chặn tải xuống cho video",
            variable=self.restrict_video
        ).grid(row=0, column=0, sticky=tk.W)
        
        # === PHẦN 5: BUTTON BACKUP ===
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=10)
        
        self.backup_button = ttk.Button(
            button_frame,
            text="🚀 Bắt đầu Backup",
            command=self.start_backup,
            state=tk.NORMAL
        )
        self.backup_button.pack(side=tk.LEFT, padx=5)
        
        # === PHẦN 5B: UPLOAD TỪ LOCAL ===
        upload_frame = ttk.LabelFrame(main_frame, text="Upload file từ máy lên Drive (cho file lỗi)", padding="10")
        upload_frame.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        upload_frame.columnconfigure(1, weight=1)
        
        ttk.Label(upload_frame, text="Folder chứa files:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.local_folder_entry = ttk.Entry(upload_frame, width=50)
        self.local_folder_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(
            upload_frame,
            text="Chọn folder",
            command=self.select_local_folder
        ).grid(row=0, column=2, padx=5, pady=5)
        
        self.use_failed_paths = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            upload_frame,
            text="Sử dụng đường dẫn từ danh sách file lỗi (upload đúng vị trí)",
            variable=self.use_failed_paths
        ).grid(row=1, column=0, columnspan=3, sticky=tk.W, padx=5, pady=5)
        
        ttk.Label(
            upload_frame,
            text="Lưu ý: Chọn folder chứa các file đã tải về máy. Tool sẽ tự động map với danh sách file lỗi để upload đúng vị trí.",
            font=("Arial", 8),
            foreground="gray"
        ).grid(row=2, column=0, columnspan=3, sticky=tk.W, padx=5, pady=5)
        
        self.upload_button = ttk.Button(
            upload_frame,
            text="📤 Upload Files",
            command=self.start_upload_local,
            state=tk.NORMAL
        )
        self.upload_button.grid(row=3, column=0, columnspan=3, pady=10)
        
        # === PHẦN 6: TIẾN ĐỘ ===
        progress_frame = ttk.LabelFrame(main_frame, text="Tiến độ", padding="10")
        progress_frame.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        progress_frame.columnconfigure(0, weight=1)
        
        self.progress_var = tk.StringVar(value="Chờ bắt đầu...")
        self.progress_label = ttk.Label(progress_frame, textvariable=self.progress_var)
        self.progress_label.grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        
        # === PHẦN 7: KẾT QUẢ ===
        result_frame = ttk.LabelFrame(main_frame, text="Kết quả", padding="10")
        result_frame.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)
        
        # Notebook để hiển thị kết quả
        self.result_notebook = ttk.Notebook(result_frame)
        self.result_notebook.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Tab thành công
        success_frame = ttk.Frame(self.result_notebook)
        self.result_notebook.add(success_frame, text="✅ Thành công")
        success_frame.columnconfigure(0, weight=1)
        success_frame.rowconfigure(0, weight=1)
        
        self.success_text = scrolledtext.ScrolledText(success_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.success_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Tab thất bại
        failed_frame = ttk.Frame(self.result_notebook)
        self.result_notebook.add(failed_frame, text="❌ Thất bại")
        failed_frame.columnconfigure(0, weight=1)
        failed_frame.rowconfigure(0, weight=1)
        
        self.failed_text = scrolledtext.ScrolledText(failed_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.failed_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    def authenticate_accounts(self):
        """Xác thực tài khoản Google Drive"""
        try:
            use_different = self.use_different_accounts.get()
            
            if use_different:
                # Xác thực tài khoản nguồn
                messagebox.showinfo(
                    "Xác thực tài khoản nguồn",
                    "Vui lòng đăng nhập với email có quyền truy cập folder nguồn"
                )
                backup_tool = DriveBackup()
                self.source_service = backup_tool.authenticate("nguồn", "credentials.json", "token_source.pickle")
                
                # Xác thực tài khoản đích
                messagebox.showinfo(
                    "Xác thực tài khoản đích",
                    "Vui lòng đăng nhập với email đích để backup dữ liệu"
                )
                self.dest_service = backup_tool.authenticate("đích", "credentials.json", "token_dest.pickle")
                
                self.auth_status_label.config(text="✅ Đã xác thực 2 tài khoản", foreground="green")
            else:
                # Xác thực 1 tài khoản
                backup_tool = DriveBackup()
                self.source_service = backup_tool.authenticate("chính", "credentials.json", "token.pickle")
                self.dest_service = self.source_service
                
                self.auth_status_label.config(text="✅ Đã xác thực tài khoản", foreground="green")
                
        except FileNotFoundError as e:
            messagebox.showerror("Lỗi", str(e))
        except Exception as e:
            messagebox.showerror("Lỗi xác thực", f"Không thể xác thực: {str(e)}")
            self.auth_status_label.config(text="❌ Xác thực thất bại", foreground="red")
    
    def update_progress(self, file_name, status, message):
        """Cập nhật tiến độ (callback từ DriveBackup)"""
        self.progress_var.set(message)
        self.root.update_idletasks()
    
    def start_backup(self):
        """Bắt đầu quá trình backup"""
        if self.is_backing_up:
            messagebox.showwarning("Cảnh báo", "Đang thực hiện backup, vui lòng đợi...")
            return
        
        if not self.source_service or not self.dest_service:
            messagebox.showerror("Lỗi", "Vui lòng xác thực tài khoản trước!")
            return
        
        dest_folder_url = self.dest_folder_entry.get().strip()
        if not dest_folder_url:
            messagebox.showerror("Lỗi", "Vui lòng nhập link folder đích!")
            return
        
        links_text = self.links_text.get("1.0", tk.END).strip()
        if not links_text:
            messagebox.showerror("Lỗi", "Vui lòng nhập ít nhất một link cần backup!")
            return
        
        # Lấy danh sách links
        item_urls = [line.strip() for line in links_text.split('\n') if line.strip()]
        
        # Xác nhận
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn backup {len(item_urls)} item(s)?"):
            return
        
        # Bắt đầu backup trong thread riêng
        self.is_backing_up = True
        self.backup_button.config(state=tk.DISABLED)
        self.progress_bar.start()
        
        thread = threading.Thread(
            target=self.backup_thread,
            args=(dest_folder_url, item_urls),
            daemon=True
        )
        thread.start()
    
    def backup_thread(self, dest_folder_url, item_urls):
        """Thread thực hiện backup"""
        try:
            # Trích xuất folder ID đích
            backup_tool = DriveBackup(progress_callback=self.update_progress)
            dest_folder_id = backup_tool.extract_id_from_url(dest_folder_url)
            
            if not dest_folder_id:
                raise ValueError("Không thể trích xuất ID từ link folder đích")
            
            # Kiểm tra folder đích có tồn tại không
            folder_info = backup_tool.get_file_info(self.dest_service, dest_folder_id)
            if not folder_info:
                raise ValueError("Không thể truy cập folder đích. Vui lòng kiểm tra quyền truy cập.")
            
            # Thực hiện backup
            restrict_video = self.restrict_video.get()
            result = backup_tool.backup_multiple_items(
                self.source_service,
                self.dest_service,
                dest_folder_id,
                item_urls,
                restrict_video
            )
            
            # Hiển thị kết quả
            self.root.after(0, self.show_results, result)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Lỗi", f"Lỗi khi backup: {str(e)}"))
        finally:
            self.root.after(0, self.backup_finished)
    
    def show_results(self, result):
        """Hiển thị kết quả backup"""
        # Xóa nội dung cũ
        self.success_text.config(state=tk.NORMAL)
        self.success_text.delete("1.0", tk.END)
        self.failed_text.config(state=tk.NORMAL)
        self.failed_text.delete("1.0", tk.END)
        
        # Hiển thị file thành công
        if result['successful_files']:
            success_content = f"Tổng: {result['successful']} file(s) thành công\n"
            success_content += f"Dung lượng: {result['total_size_gb']:.2f} GB\n"
            success_content += f"Thời gian: {result['elapsed_time']:.1f} giây\n\n"
            success_content += "=" * 50 + "\n\n"
            
            for file_info in result['successful_files']:
                path = file_info.get('path', file_info['name'])
                status = file_info.get('status', 'copied')
                if status == 'exists':
                    success_content += f"✓ Đã tồn tại: {path}\n"
                else:
                    size = file_info.get('size_mb', 0)
                    success_content += f"✓ {path} ({size:.2f} MB)\n"
            
            self.success_text.insert("1.0", success_content)
        else:
            self.success_text.insert("1.0", "Chưa có file nào được backup thành công.")
        
        # Hiển thị file thất bại
        if result['failed_files']:
            failed_content = f"Tổng: {result['failed']} file(s) thất bại\n\n"
            failed_content += "=" * 50 + "\n\n"
            
            for file_info in result['failed_files']:
                name = file_info.get('name', 'Unknown')
                path = file_info.get('path', name)
                error = file_info.get('error', 'Unknown error')
                link = file_info.get('link', '')
                
                failed_content += f"❌ {path}\n"
                failed_content += f"   Lỗi: {error}\n"
                if link:
                    failed_content += f"   Link: {link}\n"
                failed_content += "\n"
            
            self.failed_text.insert("1.0", failed_content)
        else:
            self.failed_text.insert("1.0", "Không có file nào thất bại.")
        
        self.success_text.config(state=tk.DISABLED)
        self.failed_text.config(state=tk.DISABLED)
        
        # Chuyển sang tab thất bại nếu có lỗi
        if result['failed'] > 0:
            self.result_notebook.select(1)
        
        # Hiển thị thông báo tổng kết
        message = (
            f"Hoàn thành!\n\n"
            f"Thành công: {result['successful']} file(s)\n"
            f"Thất bại: {result['failed']} file(s)\n"
            f"Dung lượng: {result['total_size_gb']:.2f} GB\n"
            f"Thời gian: {result['elapsed_time']:.1f} giây"
        )
        messagebox.showinfo("Hoàn thành", message)
    
    def backup_finished(self):
        """Kết thúc quá trình backup"""
        self.is_backing_up = False
        self.backup_button.config(state=tk.NORMAL)
        self.progress_bar.stop()
        self.progress_var.set("Hoàn thành!")
    
    def select_local_folder(self):
        """Chọn folder chứa files local"""
        folder = filedialog.askdirectory(title="Chọn folder chứa files cần upload")
        if folder:
            self.local_folder_entry.delete(0, tk.END)
            self.local_folder_entry.insert(0, folder)
    
    def start_upload_local(self):
        """Bắt đầu upload files từ local"""
        if self.is_backing_up:
            messagebox.showwarning("Cảnh báo", "Đang thực hiện backup, vui lòng đợi...")
            return
        
        if not self.dest_service:
            messagebox.showerror("Lỗi", "Vui lòng xác thực tài khoản đích trước!")
            return
        
        dest_folder_url = self.dest_folder_entry.get().strip()
        if not dest_folder_url:
            messagebox.showerror("Lỗi", "Vui lòng nhập link folder đích!")
            return
        
        local_folder = self.local_folder_entry.get().strip()
        if not local_folder:
            messagebox.showerror("Lỗi", "Vui lòng chọn folder chứa files!")
            return
        
        if not os.path.exists(local_folder):
            messagebox.showerror("Lỗi", "Folder không tồn tại!")
            return
        
        # Lấy danh sách file lỗi nếu cần
        failed_files_list = None
        if self.use_failed_paths.get():
            # Lấy từ tab thất bại
            failed_text_content = self.failed_text.get("1.0", tk.END)
            if failed_text_content.strip() and "❌" in failed_text_content:
                # Parse danh sách file lỗi từ text
                failed_files_list = self._parse_failed_files_from_text(failed_text_content)
        
        # Xác nhận
        if not messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn upload files từ folder:\n{local_folder}?"):
            return
        
        # Bắt đầu upload trong thread riêng
        self.is_backing_up = True
        self.upload_button.config(state=tk.DISABLED)
        self.progress_bar.start()
        
        thread = threading.Thread(
            target=self.upload_local_thread,
            args=(dest_folder_url, local_folder, failed_files_list),
            daemon=True
        )
        thread.start()
    
    def _parse_failed_files_from_text(self, text: str) -> List[Dict]:
        """Parse danh sách file lỗi từ text"""
        failed_files = []
        lines = text.split('\n')
        current_file = {}
        
        for line in lines:
            line = line.strip()
            if line.startswith('❌'):
                # Tên file và path
                parts = line[1:].strip().split('/')
                if len(parts) > 0:
                    file_name = parts[-1].strip()
                    path = '/'.join(parts[:-1]).strip() if len(parts) > 1 else ''
                    current_file = {'name': file_name, 'path': path}
            elif line.startswith('   Lỗi:'):
                if current_file:
                    error = line.replace('   Lỗi:', '').strip()
                    current_file['error'] = error
                    failed_files.append(current_file)
                    current_file = {}
            elif line.startswith('   Link:'):
                if current_file:
                    link = line.replace('   Link:', '').strip()
                    current_file['link'] = link
        
        return failed_files
    
    def upload_local_thread(self, dest_folder_url, local_folder, failed_files_list):
        """Thread thực hiện upload từ local"""
        try:
            # Trích xuất folder ID đích
            backup_tool = DriveBackup(progress_callback=self.update_progress)
            dest_folder_id = backup_tool.extract_id_from_url(dest_folder_url)
            
            if not dest_folder_id:
                raise ValueError("Không thể trích xuất ID từ link folder đích")
            
            # Kiểm tra folder đích có tồn tại không
            folder_info = backup_tool.get_file_info(self.dest_service, dest_folder_id)
            if not folder_info:
                raise ValueError("Không thể truy cập folder đích. Vui lòng kiểm tra quyền truy cập.")
            
            # Thực hiện upload
            restrict_video = self.restrict_video.get()
            result = backup_tool.upload_local_files_from_folder(
                self.dest_service,
                dest_folder_id,
                local_folder,
                failed_files_list,
                restrict_video,
                max_workers=4  # Số luồng
            )
            
            # Hiển thị kết quả
            self.root.after(0, self.show_results, result)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Lỗi", f"Lỗi khi upload: {str(e)}"))
        finally:
            self.root.after(0, self.upload_finished)
    
    def upload_finished(self):
        """Kết thúc quá trình upload"""
        self.is_backing_up = False
        self.upload_button.config(state=tk.NORMAL)
        self.progress_bar.stop()
        self.progress_var.set("Hoàn thành upload!")


def main():
    """Hàm main"""
    root = tk.Tk()
    app = BackupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
