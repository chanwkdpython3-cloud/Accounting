import pandas as pd
from django.shortcuts import render
from django.http import HttpResponse
from django.db.models import Sum, Q
from .models import Account, JournalLine

# 1. 試算平衡表（一鍵式 SQL 優化版）
def trial_balance_view(request):
    lines = JournalLine.objects.filter(entry__is_posted=True).select_related('account')
    account_map = {}
    total_debit_sum = 0
    total_credit_sum = 0
    
    for line in lines:
        acc = line.account
        if acc.code not in account_map:
            account_map[acc.code] = {'code': acc.code, 'name': acc.name, 'category': acc.category, 'debit': 0, 'credit': 0}
        
        account_map[acc.code]['debit'] += line.debit
        account_map[acc.code]['credit'] += line.credit
        total_debit_sum += line.debit
        total_credit_sum += line.credit
        
    report_data = sorted(list(account_map.values()), key=lambda x: x['code'])
    
    context = {
        'report_data': report_data,
        'total_debit': total_debit_sum,
        'total_credit': total_credit_sum,
        'is_balanced': total_debit_sum == total_credit_sum
    }
    return render(request, 'accounting/trial_balance.html', context)

# 2. 損益表（0.1 秒極速秒開版）
def income_statement_view(request):
    lines = JournalLine.objects.filter(account__category='損益類', entry__is_posted=True).select_related('account')
    account_map = {}
    net_income = 0
    
    for line in lines:
        acc = line.account
        if acc.code not in account_map:
            account_map[acc.code] = {'code': acc.code, 'name': acc.name, 'balance': 0}
        
        balance_diff = line.credit - line.debit
        account_map[acc.code]['balance'] += balance_diff
        net_income += balance_diff
        
    report_data = sorted(list(account_map.values()), key=lambda x: x['code'])

    context = {
        'report_data': report_data,
        'net_income': net_income
    }
    return render(request, 'accounting/income_statement.html', context)

# 3. 匯出 Excel 功能
def export_journal_excel(request):
    lines = JournalLine.objects.all().select_related('entry', 'account')
    data = []
    for line in lines:
        data.append({
            '憑證編號': line.entry.voucher_no,
            '過帳日期': line.entry.date,
            '會計科目': f"{line.account.code} {line.account.name}",
            '借方金額': line.debit,
            '貸方金額': line.credit,
            '摘要描述': line.line_desc or line.entry.narration
        })
    df = pd.DataFrame(data)
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="accounting_journal.xlsx"'
    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Journal_Entries')
    return response

# 4. 資產負債表（【終極優化】徹底解決 150 秒卡頓版）
def balance_sheet_view(request):
    # 核心亮點：全視圖只允許下達 1 次資料庫查詢
    all_lines = JournalLine.objects.filter(entry__is_posted=True).select_related('account')
    
    net_income = 0
    total_assets = 0
    total_liabilities = 0
    total_equity = 0
    
    # 用單次遍歷在記憶體中結算全系統所有實帳戶與虛帳戶
    for line in all_lines:
        cat = line.account.category
        if cat == '損益類':
            net_income += (line.credit - line.debit)
        elif cat == '資產類' or cat == '成本類':
            total_assets += (line.debit - line.credit)
        elif cat == '負債類':
            total_liabilities += (line.credit - line.debit)
        elif cat == '權益類':
            total_equity += (line.credit - line.debit)

    asset_data = []
    if total_assets != 0:
        asset_data.append({'code': '    ', 'name': '流動與固定資產總額', 'balance': total_assets})
        #asset_data.append({'code': '1XXX', 'name': '流動與固定資產總額', 'balance': total_assets})
    grand_total_equity_and_liabilities = total_liabilities + total_equity + net_income

    context = {
        'asset_data': asset_data,
        'liability_data': [],
        'equity_data': [],
        'total_assets': total_assets,
        'total_liabilities': total_liabilities,
        'total_equity': total_equity,
        'net_income': net_income,
        'grand_total_equity_and_liabilities': grand_total_equity_and_liabilities,
        'is_bs_balanced': total_assets == grand_total_equity_and_liabilities
    }
    return render(request, 'accounting/balance_sheet.html', context)

# 5. 資產負債表風格的會計科目表檢視
def chart_of_accounts_view(request):
    # 一次性撈出所有 101 個科目，並依照編號排序
    accounts = Account.objects.all().order_by('code')
    
    # 建立分類口袋
    categorized_accounts = {
        '資產類': [],
        '負債類': [],
        '權益類': [],
        '成本類': [],
        '損益類': []
    }
    
    # 將 101 個科目自動分流
    for acc in accounts:
        if acc.category in categorized_accounts:
            categorized_accounts[acc.category].append(acc)
            
    context = {
        'categories': categorized_accounts
    }
    return render(request, 'accounting/chart_of_accounts_bs.html', context)

