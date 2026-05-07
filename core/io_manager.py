# ==============================================================================
#   - Device Queue: 
#   - Device States: 
#   - I/O Request: 
# ==============================================================================

from collections import deque   # deque للطابور الفعّال



# ------------------------------------------------------------------------------
# كلاس IODevice — يمثّل جهاز I/O واحد
# ------------------------------------------------------------------------------
class IODevice:
    """
    يمثّل جهاز إدخال/إخراج واحد (مثل Printer أو Keyboard).
    كل جهاز له حالة وطابور انتظار للعمليات.
    """

    def __init__(self, name, icon=""):
        # اسم الجهاز للعرض (مثل: Printer)
        self.name = name

        # أيقونة للعرض في الـ GUI
        self.icon = icon

        # حالة الجهاز: "Available" | "Busy"
        self.status = "Available"

        # العملية الجارية على الجهاز الآن (PID)
        self.current_pid = None

        # اسم العملية الجارية (للعرض)
        self.current_process_name = "-"

        # طابور العمليات المنتظرة لهذا الجهاز
        # deque لأن الإضافة للآخر والسحب من الأول كلاهما O(1)
        self.queue = deque()

        # عدد الطلبات المعالجة (للإحصائيات)
        self.total_requests = 0

    def get_queue_size(self):
        """تُعيد عدد العمليات المنتظرة في الطابور."""
        return len(self.queue)

    def get_queue_list(self):
        """
        تُعيد قائمة بأسماء العمليات في الطابور.
        يستخدمها الـ GUI لعرض محتوى الطابور.
        """
        return [item["process_name"] for item in self.queue]


# ------------------------------------------------------------------------------
# كلاس IOManager — يدير كل الأجهزة
# ------------------------------------------------------------------------------
class IOManager:
    """
    يُحاكي 4 أجهزة I/O ويدير طلبات الوصول إليها.
    كل جهاز يعمل بشكل مستقل بطابور خاص به.
    """

    def __init__(self):
        # قاموس الأجهزة: key=اسم الجهاز، value=كائن IODevice
        # استخدمنا dict لأن الوصول بالاسم O(1)
        self.devices = {
            "Keyboard": IODevice("Keyboard", ""),
            "Printer":  IODevice("Printer",  ""),
            "Disk":     IODevice("Disk",     ""),
            "Network":  IODevice("Network",  ""),
        }

        # مرجع لـ ProcessManager لتغيير حالة العمليات عند I/O
        # يُضبط من الـ main.py بعد الإنشاء (لتجنب الاستيراد الدائري)
        self.process_manager = None

    # --------------------------------------------------------------------------
    # إرسال طلب I/O
    # --------------------------------------------------------------------------
    def send_request(self, device_name, pid, process_name):
        """
        ترسل طلب I/O من عملية لجهاز معين.

        إذا الجهاز متاح: تخصيصه للعملية مباشرةً
        إذا الجهاز مشغول: إضافة الطلب لطابور الانتظار

        تُعيد (True, رسالة) أو (False, رسالة_خطأ).
        """
        if device_name not in self.devices:
            return False, f"the device: '{device_name}' is not found ."

        device = self.devices[device_name]

        # حزمة الطلب — نخزّن PID والاسم معاً في dict
        request = {"pid": pid, "process_name": process_name}

        if device.status == "Available":
            # الجهاز حر — خصّصه مباشرة
            device.status = "Busy"
            device.current_pid = pid
            device.current_process_name = process_name
            device.total_requests += 1

            # أخبر الـ ProcessManager أن هذه العملية باتت Waiting
            if self.process_manager:
                self.process_manager.set_process_waiting(pid)

            return True, f"the request is sent from '{process_name}' to {device_name}."
        else:
            # الجهاز مشغول — أضف للطابور
            device.queue.append(request)
            return True, f"the process: '{process_name}' in wait for the {device_name} (number {device.get_queue_size()})."

    # --------------------------------------------------------------------------
    # إنهاء طلب I/O الحالي
    # --------------------------------------------------------------------------
    def complete_request(self, device_name):
        """
        تُنهي الطلب الحالي على الجهاز وتُشغّل التالي في الطابور.

        إذا الطابور فارغ: الجهاز يصبح Available
        إذا في طابور: يشتغل الطلب التالي

        تُعيد (True, رسالة) أو (False, رسالة_خطأ).
        """
        if device_name not in self.devices:
            return False, f"the device: '{device_name}' is not found ."

        device = self.devices[device_name]

        if device.status == "Available":
            return False, f"the device: {device_name} is not working right now."

        # أعِد العملية المنتهية لحالة Ready
        finished_pid = device.current_pid
        if self.process_manager and finished_pid:
            self.process_manager.set_process_ready(finished_pid)

        # هل هناك طلبات في الطابور؟
        if device.queue:
            # شغّل الطلب التالي
            next_request = device.queue.popleft()
            device.current_pid = next_request["pid"]
            device.current_process_name = next_request["process_name"]
            device.total_requests += 1

            # العملية الجديدة تصبح Waiting
            if self.process_manager:
                self.process_manager.set_process_waiting(next_request["pid"])

            return True, f"the device  {device_name}: is done  '{finished_pid}'، start '{next_request['process_name']}'."
        else:
            # لا يوجد شيء في الطابور — الجهاز يصبح حراً
            device.status = "Available"
            device.current_pid = None
            device.current_process_name = "-"
            return True, f"the device {device_name} is done  ."

    # --------------------------------------------------------------------------
    # دوال مساعدة للـ GUI
    # --------------------------------------------------------------------------
    def get_all_devices(self):
        """
        تُعيد قاموس كل الأجهزة.
        يستخدمها الـ GUI لعرض جدول الأجهزة.
        """
        return self.devices

    def get_device_names(self):
        """
        تُعيد قائمة بأسماء الأجهزة.
        يستخدمها الـ GUI لملء الـ Combobox.
        """
        return list(self.devices.keys())

    def get_stats(self):
        """
        تُعيد إحصائيات عامة عن الأجهزة.
        يستخدمها الـ GUI لعرض ملخص سريع.
        """
        busy_count = sum(1 for d in self.devices.values() if d.status == "Busy")
        total_requests = sum(d.total_requests for d in self.devices.values())
        return {
            "total_devices":   len(self.devices),
            "busy":            busy_count,
            "available":       len(self.devices) - busy_count,
            "total_requests":  total_requests,
        }
