from django.db import models

# 1. 會計科目表 (Chart of Accounts)
class Account(models.Model):
    CATEGORY_CHOICES = [
        ('資產類', '資產類'),
        ('負債類', '負債類'),
        ('權益類', '權益類'),
        ('成本類', '成本類'),
        ('損益類', '損益類'),
    ]
    STATEMENT_CHOICES = [
        ('資產負債表', '資產負債表'),
        ('損益表', '損益表'),
    ]
    
    code = models.CharField(max_length=10, unique=True, verbose_name="科目編號")
    name = models.CharField(max_length=100, verbose_name="會計科目")
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, verbose_name="科目類別")
    statement_type = models.CharField(max_length=15, choices=STATEMENT_CHOICES, verbose_name="財務報表")

    def __str__(self):
        return f"{self.code} - {self.name}"

# 2. 記帳憑證主表 (升級版：每月自動重置流水號)
class JournalEntry(models.Model):
    # 將 voucher_no 設為可空白(blank=True)，因為改由系統後端全自動生成
    voucher_no = models.CharField(max_length=30, unique=True, blank=True, verbose_name="憑證編號")
    date = models.DateField(verbose_name="過帳日期")
    narration = models.TextField(blank=True, verbose_name="摘要描述")
    is_posted = models.BooleanField(default=False, verbose_name="是否過帳")
    journal_type = models.CharField(max_length=20, default='GENERAL', verbose_name="日記帳類型")

    def __str__(self):
        return self.voucher_no

    def save(self, *args, **kwargs):
        """ 覆寫 save 函式：在寫入 PostgreSQL 前自動計算單號 """
        if not self.voucher_no:
            # 1. 提取過帳日期的年份與月份 (例如: 2026-06-21 -> "26", "06")
            year_str = self.date.strftime('%y') # 兩位數年份，如 26
            month_str = self.date.strftime('%m') # 兩位數月份，如 06
            prefix = f"JV{year_str}{month_str}-" # 生成前綴: "JV2606-"

            # 2. 查詢資料庫中，該月份目前「編號最大」的憑證
            # 尋找所有以 "JV2606-" 開頭的憑證，並依單號排序
            latest_entry = JournalEntry.objects.filter(
                voucher_no__startswith=prefix
            ).order_by('-voucher_no').first()

            if latest_entry:
                # 3. 如果這個月已經有傳票了，切出最後 4 碼數字並加 1
                # 例如最新的單號是 "JV2606-0015" -> 切出 "0015" -> 轉轉型為數字 15 -> 加 1 變成 16
                try:
                    last_serial = int(latest_entry.voucher_no.split('-')[-1])
                    new_serial = last_serial + 1
                except (ValueError, IndexError):
                    new_serial = 1
            else:
                # 4. 如果是這個月的第一筆傳票，流水號直接從 1 開始
                new_serial = 1

            # 5. 將流水號格式化為 4 位數，補零 (如: 1 -> "0001", 16 -> "0016")
            self.voucher_no = f"{prefix}{new_serial:04d}"

        # 執行 Django 原本的儲存流程
        super().save(*args, **kwargs)


# 3. 憑證分錄明細表 (Journal Lines)
class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines', verbose_name="所屬憑證")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, verbose_name="會計科目")
    debit = models.DecimalField(max_digits=15, decimal_places=2, default=0.00, verbose_name="借方金額")
    credit = models.DecimalField(max_digits=15, decimal_places=2, default=0.00, verbose_name="貸方金額")
    line_desc = models.CharField(max_length=255, blank=True, verbose_name="明細備註")

    def __str__(self):
        return f"{self.entry.voucher_no} - {self.account.name}"



