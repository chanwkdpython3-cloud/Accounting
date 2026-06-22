from django.contrib import admin
from django.core.exceptions import ValidationError
from django import forms
from .models import Account, JournalEntry, JournalLine

# 1. 註冊會計科目表
@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'category', 'statement_type')
    search_fields = ('code', 'name')
    list_filter = ('category', 'statement_type')

# 2. 內嵌分錄明細表格
class JournalLineInline(admin.TabularInline):
    model = JournalLine
    extra = 2
    fields = ('account', 'debit', 'credit', 'line_desc')

# 3. 註冊記帳憑證主表並加上「借貸平衡內控檢核」
@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('voucher_no', 'date', 'journal_type', 'is_posted', 'narration')
    search_fields = ('voucher_no', 'narration')
    list_filter = ('date', 'journal_type', 'is_posted')
    inlines = [JournalLineInline]
    
    # 關鍵加裝：讓單號在後台介面變成唯讀，防止人工竄改，完全交由系統自動算號
    readonly_fields = ('voucher_no',) 


    def save_formset(self, request, form, formset, change):
        """ 在儲存明細表單時，嚴格檢驗複式簿記的借貸相抵邏輯 """
        instances = formset.save(commit=False)
        
        # 1. 計算該張傳票畫面上所有分錄的借貸總額
        total_debit = 0
        total_credit = 0
        
        # 包含本次新增、修改以及原本就存在的明細資料
        for line_form in formset.forms:
            if line_form.cleaned_data and not line_form.cleaned_data.get('DELETE', False):
                total_debit += line_form.cleaned_data.get('debit', 0) or 0
                total_credit += line_form.cleaned_data.get('credit', 0) or 0

        # 2. 專家級商業邏輯審查：若借方不等於貸方，直接拋出異常阻止資料庫寫入
        if total_debit != total_credit:
            raise ValidationError(
                f"【ERP 系統拒絕過帳】傳票借貸方不平衡！當前借方總額：${total_debit:,.2f}，貸方總額：${total_credit:,.2f}。兩者差額：${abs(total_debit - total_credit):,.2f}。"
            )
            
        # 3. 驗證通過，執行標準的一鍵式連鎖儲存
        formset.save()
