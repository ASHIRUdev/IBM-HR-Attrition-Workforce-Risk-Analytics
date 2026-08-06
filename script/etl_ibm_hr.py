from pathlib import Path
import pandas as pd
import numpy as np

# Automatically resolve paths relative to the project root
BASE_DIR = Path(__file__).resolve().parent.parent

def run_hr_etl():
    print("🚀 Starting IBM HR Attrition Pipeline...")

    # 1. Load raw dataset from /data folder
    raw_path = BASE_DIR / 'data' / 'raw_hr_data.csv'
    df = pd.read_csv(raw_path)
    print(f"   - Raw Dataset Loaded: {df.shape[0]} rows, {df.shape[1]} columns")

    # 2. Drop useless single-value/constant columns
    drop_cols = ['EmployeeCount', 'Over18', 'StandardHours']
    df = df.drop(columns=[c for c in drop_cols if c in df.columns])

    # 3. Clean & Rename Columns to Snake Case
    df.columns = df.columns.str.replace('(?<=\\w)(?=[A-Z])', '_', regex=True).str.lower()
    df = df.rename(columns={'employee_number': 'employee_id'})

    # 4. Feature Engineering
    # Binary Attrition Flag
    df['attrition_flag'] = df['attrition'].apply(lambda x: 1 if str(x).strip().lower() == 'yes' else 0)

    # Age Groups
    age_bins = [0, 29, 39, 49, 100]
    age_labels = ['Under 30', '30-39', '40-49', '50+']
    df['age_group'] = pd.cut(df['age'], bins=age_bins, labels=age_labels)

    # Years at Company Buckets
    tenure_bins = [-1, 2, 5, 10, 100]
    tenure_labels = ['0-2 Years', '3-5 Years', '6-10 Years', '10+ Years']
    df['tenure_group'] = pd.cut(df['years_at_company'], bins=tenure_bins, labels=tenure_labels)

    # 5. Extract Dimension Tables (Star Schema Setup)
    
    # Dim 1: Satisfaction Level Lookup
    satisfaction_lookup = pd.DataFrame({
        'rating_id': [1, 2, 3, 4],
        'satisfaction_label': ['Low', 'Medium', 'High', 'Very High']
    })

    # Dim 2: Unique Department & Job Roles
    dim_jobs = df[['department', 'job_role', 'education_field']].drop_duplicates().reset_index(drop=True)
    dim_jobs['job_profile_id'] = ['JOB_' + str(i + 101) for i in dim_jobs.index]

    # Map job_profile_id back to main dataframe
    df = df.merge(dim_jobs, on=['department', 'job_role', 'education_field'], how='left')

    # Drop text columns from fact table, but KEEP 'job_profile_id' as Foreign Key
    fact_table = df.drop(columns=['department', 'job_role', 'education_field'])

    # 6. Export Clean CSVs to /output folder (Overwrites existing files)
    output_dir = BASE_DIR / 'output'
    output_dir.mkdir(parents=True, exist_ok=True)

    fact_table.to_csv(output_dir / 'fact_employee_attrition.csv', index=False)
    dim_jobs.to_csv(output_dir / 'dim_job_profiles.csv', index=False)
    satisfaction_lookup.to_csv(output_dir / 'dim_satisfaction_levels.csv', index=False)

    print("✅ ETL Execution Completed Successfully!")
    print(f"   - Fact Table: 'fact_employee_attrition.csv' ({len(fact_table)} rows)")
    print(f"   - Dim Table: 'dim_job_profiles.csv'")
    print(f"   - Dim Table: 'dim_satisfaction_levels.csv'")

if __name__ == '__main__':
    run_hr_etl()
