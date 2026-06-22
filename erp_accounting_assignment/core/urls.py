from django.contrib import admin
from django.urls import path
from accounting import views  # 引入會計報表邏輯


urlpatterns = [
    path('admin/', admin.site.urls),
    path('report/trial-balance/', views.trial_balance_view, name='trial_balance'),
    path('report/income-statement/', views.income_statement_view, name='income_statement'),
    path('report/balance-sheet/', views.balance_sheet_view, name='balance_sheet'),
    path('report/chart-of-accounts/', views.chart_of_accounts_view, name='chart_of_accounts'), # <-- 加上這行
    path('export/journal/', views.export_journal_excel, name='export_journal'),
]
