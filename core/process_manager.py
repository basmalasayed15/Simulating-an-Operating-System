# ==============================================================================
#   - PCB  (Process Control Block)
#   -  New → Ready → Running → Waiting / Terminated
#   -  Round Robin | FIFO | Priority
# ==============================================================================

from collections import deque   # deque = طابور فعّال للإضافة والحذف من الطرفين


# ------------------------------------------------------------------------------
# كلاس Process — يمثّل بطاقة هوية عملية واحدة (PCB)
# ------------------------------------------------------------------------------
class Process:
    """
    يمثّل عملية واحدة في النظام.
    كل عملية لها معرّف فريد (PID) وبيانات تصف حجمها واحتياجاتها.
    """

    def __init__(self, pid, name, priority, memory_size, burst_time):
        # PID: رقم تعريفي فريد لكل عملية (مثل رقم الهوية)
        self.pid = pid

        # اسم العملية كما يراه المستخدم
        self.name = name

        # الأولوية: رقم أصغر = أولوية أعلى (1 = أعلى, 5 = أدنى)
        self.priority = priority

        # حجم الذاكرة المطلوبة بالـ KB
        self.memory_size = memory_size

        # burst_time: الوقت الكلي الذي تحتاجه العملية لتنتهي (بوحدات الـ quantum)
        self.burst_time = burst_time

        # remaining_time: الوقت المتبقي — يتناقص مع كل جولة جدولة
        self.remaining_time = burst_time

        # state: الحالة الحالية للعملية
        # القيم الممكنة: "Ready" | "Running" | "Waiting" | "Terminated"
        self.state = "Ready"


# ------------------------------------------------------------------------------
# كلاس ProcessManager — يدير قائمة العمليات وخوارزميات الجدولة
# ------------------------------------------------------------------------------
class ProcessManager:
    """
    المتحكم الرئيسي في العمليات.
    يحتفظ بقائمة كل العمليات ويُطبّق خوارزمية الجدولة المختارة.
    """

    def __init__(self):
        # قائمة تحتوي على كل العمليات (بما فيها المنتهية — للتاريخ)
        self.processes = []

        # ready_queue: طابور العمليات الجاهزة لتشتغل (تُضاف وتُسحب منه)
        # استخدمنا deque لأن العملية على الجانب لأن الإضافة للآخر والسحب من الأول O(1)
        self.ready_queue = deque()

        # العملية التي تشتغل الآن على الـ CPU (واحدة فقط في كل لحظة)
        self.current_process = None

        # العداد الذي يُولّد PID فريد لكل عملية جديدة
        self.next_pid = 1

        # quantum: وحدة الوقت في Round Robin
        # كل عملية تشتغل quantum وحدات ثم تنتقل للتالية
        self.quantum = 2

        # الخوارزمية الافتراضية عند بدء البرنامج
        self.algorithm = "Round Robin"

    # --------------------------------------------------------------------------
    # إنشاء عملية جديدة
    # --------------------------------------------------------------------------
    def create_process(self, name, priority, memory_size, burst_time):
        """
        تُنشئ عملية جديدة وتُضيفها لقائمة العمليات وطابور الجاهزين.
        تُعيد كائن العملية الجديدة ليستخدمه الـ GUI في تحديث الجدول.
        """
        # إنشاء كائن العملية بالبيانات المُدخلة
        new_process = Process(
            pid=self.next_pid,
            name=name,
            priority=int(priority),
            memory_size=int(memory_size),
            burst_time=int(burst_time)
        )

        # إضافتها لقائمة الكل (للعرض)
        self.processes.append(new_process)

        # إضافتها لطابور الجاهزين (لتشتغل عند الجدولة)
        self.ready_queue.append(new_process)

        # تحديث العداد للعملية التالية
        self.next_pid += 1

        return new_process

    # --------------------------------------------------------------------------
    # إنهاء عملية
    # --------------------------------------------------------------------------
    def terminate_process(self, pid):
        """
        تُغيّر حالة العملية إلى Terminated وتُزيلها من الطابور.
        لا نحذفها من القائمة الكاملة حتى تبقى في السجل.
        تُعيد True إذا وجدتها، False إذا لم تجدها.
        """
        for process in self.processes:
            if process.pid == pid:
                process.state = "Terminated"

                # إزالتها من طابور الجاهزين إن كانت فيه
                if process in self.ready_queue:
                    self.ready_queue.remove(process)

                # إذا كانت هي العملية الجارية، أوقفها
                if self.current_process == process:
                    self.current_process = None

                return True
        return False

    # --------------------------------------------------------------------------
    # خطوة جدولة واحدة (بحسب الخوارزمية المختارة)
    # --------------------------------------------------------------------------
    def schedule_next(self):
        """
        تُنفّذ خطوة جدولة واحدة بحسب الخوارزمية المختارة.
        تُعيد العملية التي تشتغل الآن، أو None إذا لا يوجد شيء.
        """
        if self.algorithm == "Round Robin":
            return self._round_robin()
        elif self.algorithm == "FIFO":
            return self._fifo()
        elif self.algorithm == "Priority":
            return self._priority()
        return None

    # --------------------------------------------------------------------------
    # خوارزمية Round Robin
    # --------------------------------------------------------------------------
    def _round_robin(self):
        """
        كل عملية تأخذ quantum وحدات ثم تعود لآخر الطابور.
        الأعدل للعمليات لأنها تتشارك وقت الـ CPU بالتساوي.
        """
        # إذا كانت هناك عملية جارية، اطرح منها الـ quantum
        if self.current_process and self.current_process.state == "Running":
            self.current_process.remaining_time -= self.quantum

            if self.current_process.remaining_time <= 0:
                # انتهت! غيّر حالتها لـ Terminated
                self.current_process.remaining_time = 0
                self.current_process.state = "Terminated"
            else:
                # لا تزال تحتاج وقت — أعدها لآخر الطابور
                self.current_process.state = "Ready"
                self.ready_queue.append(self.current_process)

        # إذا الطابور فارغ، لا يوجد شيء يشتغل
        if not self.ready_queue:
            self.current_process = None
            return None

        # شغّل أول عملية في الطابور
        self.current_process = self.ready_queue.popleft()
        self.current_process.state = "Running"
        return self.current_process

    # --------------------------------------------------------------------------
    # خوارزمية FIFO (First In First Out)
    # --------------------------------------------------------------------------
    def _fifo(self):
        """
        الأول في الطابور يشتغل حتى ينتهي تماماً قبل ما يجي التالي.
        بسيطة لكن غير عادلة إذا كانت عملية طويلة في الأول.
        """
        # إذا في عملية جارية وما انتهت، استمر معها
        if self.current_process and self.current_process.state == "Running":
            self.current_process.remaining_time -= 1
            if self.current_process.remaining_time <= 0:
                self.current_process.remaining_time = 0
                self.current_process.state = "Terminated"
                self.current_process = None
            else:
                return self.current_process

        # جيب التالية من الطابور
        if not self.ready_queue:
            return None

        self.current_process = self.ready_queue.popleft()
        self.current_process.state = "Running"
        return self.current_process

    # --------------------------------------------------------------------------
    # خوارزمية Priority
    # --------------------------------------------------------------------------
    def _priority(self):
        """
        العملية ذات الأولوية الأعلى (رقم أصغر) تشتغل الأول.
        نرتب الطابور كل خطوة حسب الأولوية.
        """
        # إنهاء العملية الجارية إذا انتهت
        if self.current_process and self.current_process.state == "Running":
            self.current_process.remaining_time -= self.quantum
            if self.current_process.remaining_time <= 0:
                self.current_process.remaining_time = 0
                self.current_process.state = "Terminated"
                self.current_process = None
            else:
                self.current_process.state = "Ready"
                self.ready_queue.append(self.current_process)
                self.current_process = None

        if not self.ready_queue:
            return None

        # رتّب الطابور بحسب الأولوية (الأصغر = الأعلى أولوية)
        sorted_queue = sorted(self.ready_queue, key=lambda p: p.priority)
        self.ready_queue = deque(sorted_queue)

        self.current_process = self.ready_queue.popleft()
        self.current_process.state = "Running"
        return self.current_process

    # --------------------------------------------------------------------------
    # دوال مساعدة لاستخدام الـ GUI
    # --------------------------------------------------------------------------
    def get_all_active(self):
        """
        تُعيد قائمة العمليات النشطة فقط (غير المنتهية).
        يستخدمها الـ GUI لعرض الجدول.
        """
        return [p for p in self.processes if p.state != "Terminated"]

    def get_all_processes(self):
        """تُعيد كل العمليات بما فيها المنتهية (للسجل الكامل)."""
        return self.processes

    def get_stats(self):
        """
        تُعيد إحصائيات سريعة عن حالة العمليات.
        يستخدمها الـ GUI لعرض الأرقام في أسفل الجدول.
        """
        active = self.get_all_active()
        return {
            "total":      len(active),
            "running":    sum(1 for p in active if p.state == "Running"),
            "ready":      sum(1 for p in active if p.state == "Ready"),
            "waiting":    sum(1 for p in active if p.state == "Waiting"),
            "terminated": sum(1 for p in self.processes if p.state == "Terminated"),
        }

    def set_algorithm(self, algo):
        """
        يُغيّر خوارزمية الجدولة.
        يُستدعى من الـ GUI عند اختيار المستخدم من القائمة المنسدلة.
        """
        self.algorithm = algo

    def set_process_waiting(self, pid):
        """
        يُغيّر حالة العملية إلى Waiting (تنتظر I/O).
        يُستدعى من الـ IOManager عند إرسال طلب I/O.
        """
        for p in self.processes:
            if p.pid == pid:
                p.state = "Waiting"
                if p in self.ready_queue:
                    self.ready_queue.remove(p)
                return True
        return False

    def set_process_ready(self, pid):
        """
        يُعيد العملية لحالة Ready بعد انتهاء I/O.
        يُستدعى من الـ IOManager عند الانتهاء من الجهاز.
        """
        for p in self.processes:
            if p.pid == pid and p.state == "Waiting":
                p.state = "Ready"
                self.ready_queue.append(p)
                return True
        return False
