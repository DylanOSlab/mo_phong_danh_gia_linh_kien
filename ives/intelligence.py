"""Deterministic evidence-linked investigation suggestions; no AI provider calls."""
def insights(structural, measurements, geometry, source_path):
    findings=[]
    if structural['requirement']['decision']=='INDETERMINATE':
        findings.append({'id':'study_mesh','recommendation_vi':'Nghiên cứu hội tụ lưới và điều kiện tải cho đúng trường hợp trước khi kết luận yêu cầu.','evidence':[source_path]})
    if any(m['comparison']!='WITHIN_DECLARED_TOLERANCE' for m in measurements):
        findings.append({'id':'review_measurement','recommendation_vi':'Kiểm tra thiết bị đo, độ bất định và đo lại các kích thước chưa được xác định hoặc nằm ngoài dung sai.','evidence':['measurement_assessment.json']})
    if geometry.get('rule',{}).get('status')=='NOT_MET':
        findings.append({'id':'review_screening','recommendation_vi':'Xem lại kích thước tối thiểu so với quy tắc sàng lọc đã khai báo; chưa kết luận khả năng chế tạo.','evidence':['geometry_analysis.json']})
    findings.append({'id':'physical_validation','recommendation_vi':'Đối chiếu giả thiết vật liệu và tải với phép thử vật lý phù hợp trước khi dùng kết quả.','evidence':[source_path]})
    return {'schema':'ives-deterministic-insights-v1','provider':{'state':'UNAVAILABLE','reason':'no AI provider configured; no external calls'},'findings':findings}
