# core/file_system.py
#   - Create
#   - Delete
#   - Read
#   - Write
#   - List

import datetime   



class FileEntry:


    def __init__(self, name, content=""):
        # اسم الملف (مثل: readme.txt)
        self.name = name

        # محتوى الملف كنص عادي
        self.content = content

        # تاريخ ووقت الإنشاء — يُعرض في تفاصيل الملف
        self.created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # تاريخ آخر تعديل
        self.modified_at = self.created_at

    def get_size(self):

        return len(self.content.encode('utf-8'))


#the main file system class
class FileSystem:

    def __init__(self):
        self.files = {}

        self._add_sample_files()

    def _add_sample_files(self):

        samples = {
            "readme.txt":  "Welcome to OS Simulator!\nThis is a sample file.\nYou can read and write files using this simulated file system.",
            "data.txt":    "Process data storage file.\nLine 1: CPU usage 45%\nLine 2: Memory usage 60%",
            "notes.txt":   "Team notes:\n- Implement Round Robin\n- Test memory allocation\n- Add I/O simulation",
        }
        for name, content in samples.items():
            entry = FileEntry(name, content)
            self.files[name] = entry

#create new file 
    def create_file(self, name):

        name = name.strip()

        if not name:
            return False, "please enter the file name"

        if name in self.files:
            return False, f" the '{name}' is already exists"

        if "." not in name:
            name = name + ".txt"

        self.files[name] = FileEntry(name)
        return True, f"The file '{name}' was created successfully"

#delete file 
    def delete_file(self, name):

        if name not in self.files:
            return False, f"the'{name}'is not found."

        del self.files[name]
        return True, f"the file:'{name}' id deleted succesfully ."

#read file 
    def read_file(self, name):

        if name not in self.files:
            return False, f"the file:'{name}' is not found."

        return True, self.files[name].content

#write file 
    def write_file(self, name, content):

        if name not in self.files:
            return False, f"the file:'{name}' is not found."

        self.files[name].content = content
        # تحديث وقت التعديل
        self.files[name].modified_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return True, f"the file:'{name}' saved succesfully ."

#connect with the GUI
#show a list of files with detils 
    def list_files(self):
        return sorted(self.files.keys())  

    def get_file_info(self, name):
        return self.files.get(name, None)

    def get_total_size(self):
        return sum(f.get_size() for f in self.files.values())

    def file_exists(self, name):
        return name in self.files
