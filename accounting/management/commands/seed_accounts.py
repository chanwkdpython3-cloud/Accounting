import os
import pandas as pd
from django.core.management.base import BaseCommand
from accounting.models import Account

class Command(BaseCommand):
    help = '從外部 CSV 檔案動態匯入會計科目表表單數據'

    def handle(self, *args, **kwargs):
        csv_path = '/home/chanwkd/Python_Projects/erp_accounting/會計科目表1.csv'
        
        if not os.path.exists(csv_path):
            self.stdout.write(self.style.ERROR(f"【錯誤】找不到 CSV 檔案：{csv_path}"))
            return

        self.stdout.write(self.style.WARNING('正在對 101 個科目進行高強度資料清洗與匯入...'))
        
        try:
            # 讀取 CSV，並自動跳過完全空白的行
            df = pd.read_csv(csv_path, encoding='utf-8-sig', skip_blank_lines=True)
            df.columns = df.columns.str.strip()
            
            created_count = 0
            updated_count = 0
            skipped_count = 0

            for index, row in df.iterrows():
                # 檢查這行資料是不是空的，如果是空的就直接跳過，不干擾後續讀取
                if pd.isna(row['科目編號']) or pd.isna(row['會計科目']):
                    skipped_count += 1
                    continue
                
                # 【關鍵修正】：防止 Excel 自動把科目編號變成 1001.0
                raw_code = str(row['科目編號']).split('.')[0]
                code = raw_code.strip()
                
                name = str(row['會計科目']).strip()
                category = str(row['科目類別']).strip()
                statement_type = str(row['財務報表']).strip()

                # 跳過標頭重複或不正常的欄位
                if code == '科目編號' or not code:
                    continue

                account, created = Account.objects.update_or_create(
                    code=code,
                    defaults={
                        'name': name,
                        'category': category,
                        'statement_type': statement_type
                    }
                )
                if created:
                    created_count += 1
                else:
                    updated_count += 1

            self.stdout.write(self.style.SUCCESS(
                f'🎉 全數導入完成！成功新增：{created_count} 個，更新：{updated_count} 個，自動跳過空白無效行：{skipped_count} 行！'
            ))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"【未知錯誤】發生異常：{e}"))
