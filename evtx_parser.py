"""
EVTX 檔案解析模組
用於解析 Windows 事件日誌檔案並提取結構化資料
"""
import struct
import xml.etree.ElementTree as ET
from datetime import datetime

import Evtx.Evtx as evtx


def parse_evtx_file(filepath, progress_callback=None, filter_immediately=True):
    """
    解析 EVTX 檔案並返回事件列表
    
    Args:
        filepath: EVTX 檔案路徑
        progress_callback: 進度回調函數 (current, total) -> None
        filter_immediately: 是否在解析時立即過濾，只保留 Critical 和 Warning
        
    Returns:
        list: 包含事件字典的列表
    """
    events = []
    
    try:
        # 先嘗試計算總記錄數（用於進度顯示）
        total_records = None
        try:
            with evtx.Evtx(filepath) as log:
                # 嘗試獲取總數（這可能需要遍歷一次）
                record_count = 0
                for _ in log.records():
                    record_count += 1
                total_records = record_count
        except:
            pass
        
        # 實際解析
        with evtx.Evtx(filepath) as log:
            current = 0
            for record in log.records():
                current += 1
                
                # 報告進度
                if progress_callback:
                    if total_records:
                        progress_callback(current, total_records)
                    elif current % 100 == 0:
                        # 每 100 條記錄報告一次（當無法獲取總數時）
                        progress_callback(current, None)
                
                try:
                    event_data = parse_event_record(record)
                    if event_data:
                        # 如果啟用即時過濾，只保留 Critical 和 Warning
                        if filter_immediately:
                            level = str(event_data.get('level', '0'))
                            level_name = event_data.get('level_name', '').lower()
                            
                            # 只保留 Critical (1) 和 Warning (3)
                            if level == '1' or level == '3' or 'critical' in level_name or 'warning' in level_name:
                                events.append(event_data)
                        else:
                            events.append(event_data)
                except Exception as e:
                    # 跳過無法解析的記錄
                    continue
    
    except Exception as e:
        raise Exception(f"無法讀取 EVTX 檔案: {str(e)}")
    
    return events

def parse_event_record(record):
    """
    解析單一事件記錄
    
    Args:
        record: EVTX 記錄物件
        
    Returns:
        dict: 包含事件資訊的字典
    """
    try:
        # 取得 XML 內容
        xml_content = record.xml()
        root = ET.fromstring(xml_content)
        
        # 定義命名空間
        ns = {'ns': 'http://schemas.microsoft.com/win/2004/08/events/event'}
        
        # 提取基本資訊
        system = root.find('.//ns:System', ns)
        if system is None:
            return None
        
        # 事件 ID
        event_id_elem = system.find('ns:EventID', ns)
        event_id = event_id_elem.text if event_id_elem is not None else 'N/A'
        
        # 時間戳
        time_created = system.find('ns:TimeCreated', ns)
        if time_created is not None:
            timestamp = time_created.get('SystemTime', '')
            # 轉換為可讀格式
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                timestamp = dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass
        else:
            timestamp = 'N/A'
        
        # 級別
        level_elem = system.find('ns:Level', ns)
        level = level_elem.text if level_elem is not None else '0'
        level_name = get_level_name(level)
        
        # 來源
        provider = system.find('ns:Provider', ns)
        source = provider.get('Name', 'N/A') if provider is not None else 'N/A'
        
        # 電腦名稱
        computer = system.find('ns:Computer', ns)
        computer_name = computer.text if computer is not None else 'N/A'
        
        # 事件資料
        event_data = root.find('.//ns:EventData', ns)
        data_dict = {}
        if event_data is not None:
            for data in event_data.findall('ns:Data', ns):
                name = data.get('Name', '')
                value = data.text if data.text else ''
                if name:
                    data_dict[name] = value
        
        # 訊息
        message = ' '.join([v for v in data_dict.values() if v])[:200]
        if not message:
            message = f"Event ID: {event_id}"
        
        return {
            'event_id': event_id,
            'timestamp': timestamp,
            'level': level,
            'level_name': level_name,
            'source': source,
            'computer': computer_name,
            'message': message,
            'data': data_dict,
            'raw_xml': xml_content
        }
    
    except Exception as e:
        return None

def get_level_name(level):
    """
    將級別代碼轉換為名稱
    
    Args:
        level: 級別代碼字串
        
    Returns:
        str: 級別名稱
    """
    level_map = {
        '1': 'Critical',
        '2': 'Error',
        '3': 'Warning',
        '4': 'Information',
        '5': 'Verbose'
    }
    return level_map.get(str(level), f'Level {level}')

def filter_critical_warning_events(events):
    """
    過濾出嚴重（Critical）和警告（Warning）級別的事件
    
    Args:
        events: 事件列表
        
    Returns:
        list: 過濾後的事件列表
    """
    filtered = []
    for event in events:
        level = str(event.get('level', '0'))
        level_name = event.get('level_name', '').lower()
        
        # 過濾 Critical (1) 和 Warning (3)
        if level == '1' or level == '3' or 'critical' in level_name or 'warning' in level_name:
            filtered.append(event)
    
    return filtered

