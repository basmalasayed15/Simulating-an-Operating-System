# ==============================================================================
#   - Dynamic Partitioning:
#   - First-Fit Algorithm: 
#   - Fragmentation:
# ==============================================================================


#memory class
class MemoryBlock:
    """
    يمثّل قطعة متجاورة من الذاكرة.
    يمكن أن تكون مخصصة لعملية أو حرة.
    """

    def __init__(self, start, size, pid=None, process_name=""):
        # start: عنوان البداية بالـ KB (مثل 0, 120, 200...)
        self.start = start

        # size: حجم هذا البلوك بالـ KB
        self.size = size

        # pid: رقم العملية المستخدمة لهذا البلوك (None = بلوك حر)
        self.pid = pid

        # process_name: اسم العملية للعرض في الـ GUI
        self.process_name = process_name

        # is_free: True = بلوك حر، False = بلوك مستخدم
        self.is_free = (pid is None)


#memory manger
class MemoryManager:
    """
    يُحاكي إدارة ذاكرة RAM بحجم محدد.
    يستخدم خوارزمية First-Fit لتخصيص الذاكرة:
    أول بلوك حر بحجم كافٍ يُستخدم.
    """

    # الحجم الكلي للذاكرة المحاكاة بالـ KB
    TOTAL_MEMORY = 1024

    def __init__(self):
        # في البداية: ذاكرة واحدة كاملة حرة بحجم TOTAL_MEMORY
        # كل عملية تخصيص ستُقسّم هذا البلوك
        self.blocks = [MemoryBlock(start=0, size=self.TOTAL_MEMORY)]

#a space for a new process
    def allocate(self, pid, process_name, size):
        """
        تُخصّص ذاكرة لعملية جديدة باستخدام خوارزمية First-Fit.

        الخوارزمية:
        1. ابحث عن أول بلوك حر بحجم >= size
        2. إذا وجدته: خصّص منه القدر المطلوب
        3. إذا تبقّى جزء: اتركه بلوكاً حراً جديداً
        4. إذا لم تجد: أعِد False (الذاكرة ممتلئة)

        تُعيد True عند النجاح، False عند الفشل.
        """
        size = int(size)

        for i, block in enumerate(self.blocks):
            # شرط التخصيص: البلوك حر وكبير بما يكفي
            if block.is_free and block.size >= size:

                # حالة 1: البلوك أكبر من المطلوب → اقسمه
                if block.size > size:
                    # بلوك جديد حر بالجزء المتبقي
                    remaining = MemoryBlock(
                        start=block.start + size,
                        size=block.size - size
                    )
                    # أدخل البلوك الحر الجديد بعد البلوك الحالي
                    self.blocks.insert(i + 1, remaining)

                # حالة 2: البلوك بنفس الحجم المطلوب → استخدمه كله
                # تحديث البلوك الحالي ليصبح مستخدماً
                block.size = size
                block.is_free = False
                block.pid = pid
                block.process_name = process_name
                return True

        # لم نجد بلوكاً مناسباً → الذاكرة ممتلئة
        return False

#free a space from a end process
    def free(self, pid):
        """
        تُحرّر الذاكرة المخصصة للعملية ذات الـ pid المحدد.
        بعد التحرير، يحاول دمج البلوكات الحرة المتجاورة لتجنب الـ Fragmentation.
        تُعيد True إذا وجدت البلوك، False إذا لم تجده.
        """
        found = False
        for block in self.blocks:
            if block.pid == pid:
                # حرّر البلوك
                block.is_free = True
                block.pid = None
                block.process_name = ""
                found = True

        if found:
            # دمج البلوكات الحرة المتجاورة (Coalescing)
            # يمنع تجزّؤ الذاكرة بعد عمليات متعددة
            self._merge_free_blocks()

        return found

#make the free blocks as a one block 
    def _merge_free_blocks(self):
        """
        تدمج البلوكات الحرة المتجاورة في بلوك واحد أكبر.
        مثال: [حر 100KB] + [حر 50KB] → [حر 150KB]
        هذا يُقلّل الـ Fragmentation ويجعل الذاكرة أكثر استخداماً.
        """
        i = 0
        while i < len(self.blocks) - 1:
            current = self.blocks[i]
            next_block = self.blocks[i + 1]

            # إذا كلا البلوكين حران، ادمجهما
            if current.is_free and next_block.is_free:
                current.size += next_block.size  
                self.blocks.pop(i + 1)           
                
            else:
                i += 1


    def get_blocks(self):
        """
        تُعيد قائمة كل البلوكات (حرة ومستخدمة).
        يستخدمها الـ GUI لرسم خريطة الذاكرة على الـ Canvas.
        """
        return self.blocks

    def get_stats(self):
        """
        تُعيد إحصائيات سريعة عن استخدام الذاكرة.
        يستخدمها الـ GUI لعرض (إجمالي / مستخدم / حر) في الأعلى.
        """
        used = sum(b.size for b in self.blocks if not b.is_free)
        free = self.TOTAL_MEMORY - used
        return {
            "total": self.TOTAL_MEMORY,
            "used":  used,
            "free":  free,
            "usage_percent": round((used / self.TOTAL_MEMORY) * 100, 1)
        }

    def has_enough_memory(self, size):
        """
        يتحقق إذا كان هناك بلوك حر كافٍ لتخصيص size KB.
        يُستخدم للتحقق قبل إنشاء عملية جديدة.
        """
        return any(b.is_free and b.size >= int(size) for b in self.blocks)

    def reset(self):
        """
        يُعيد الذاكرة لحالتها الابتدائية (بلوك حر واحد كامل).
        مفيد لإعادة تشغيل المحاكاة من الصفر.
        """
        self.blocks = [MemoryBlock(start=0, size=self.TOTAL_MEMORY)]
