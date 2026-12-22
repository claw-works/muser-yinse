#!/usr/bin/env python3
"""
修复choir音源的wobble值：depth限制为0.12，cents限制为3.0
"""

import json
import os
import glob

def fix_choir_wobble():
    choir_dir = "/Users/wellxie/projects/claw-works/muser-yinse/instruments/blow/thepok"
    
    # 找到所有choir音源的yinse.json文件
    choir_files = glob.glob(os.path.join(choir_dir, "choir-*", "*.yinse.json"))
    
    print(f"找到 {len(choir_files)} 个choir音源文件")
    
    for file_path in choir_files:
        print(f"处理: {file_path}")
        
        try:
            # 读取文件
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # 检查是否已有wobble字段
            if 'wobble' not in data:
                print(f"  {os.path.basename(file_path)}: 没有wobble字段，跳过")
                continue
            
            old_wobble = data['wobble'].copy()
            
            # 修复wobble值
            # depth: 限制为0.12（合奏音源的最大值）
            # cents: 限制为3.0（合奏音源的最大值）
            # rate_hz: 保持原值
            data['wobble'] = {
                'depth': min(old_wobble.get('depth', 0.54), 0.12),
                'cents': min(old_wobble.get('cents', 50.0), 3.0),
                'rate_hz': old_wobble.get('rate_hz', 10.0)
            }
            
            # 添加ensemble字段（如果不存在）
            if 'ensemble' not in data:
                # choir音源应该被识别为合奏，5个歌手（3-10的中位数）
                data['ensemble'] = {
                    'voices': 5,
                    'cents': round(min(old_wobble.get('cents', 50.0), 25.0), 2)  # 限制在25.0以内
                }
            
            # 确保mono字段正确（合奏音源应该是多声道）
            if data.get('mono', False) and 'ensemble' in data:
                data['mono'] = False
            
            print(f"  {os.path.basename(file_path)}: wobble {old_wobble} -> {data['wobble']}")
            
            # 写回文件
            with open(file_path, 'w') as f:
                json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
                
        except Exception as e:
            print(f"  处理 {file_path} 时出错: {e}")
    
    print("完成！")

if __name__ == "__main__":
    fix_choir_wobble()