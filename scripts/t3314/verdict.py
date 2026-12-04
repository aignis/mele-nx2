"""Bank HUD adapter driven solely by reader results and declared doubles."""
def format_verdict(report,cp_doubles):
 if not report.get('sequence_valid'):
  return 'ERROR','CAPTURA ERROR\nFASE / INTEGRIDAD INCOHERENTE'
 joint=report.get('joint_report')
 if joint is not None and not joint.get('core_complete'):
  return 'ERROR','CAPTURA ERROR\nCORTES / CPU / TICKETS INCOMPLETOS'
 reports=report.get('common_clock_reports',{})
 if any(not q.get('eligible')for q in reports.values()):
  return 'ERROR','CAPTURA ERROR\nRELOJ / FASE INCOHERENTE'
 if not report.get('clock_coverage'):
  return 'PENDIENTE','CAPTURA PENDIENTE\nFALTAN DATOS DE RELOJ'
 if cp_doubles:
  return 'PENDIENTE','CAPTURA PENDIENTE\nCP DOBLE - ESCENA/IMAGEN PENDIENTES'
 if not report.get('complete'):
  return 'PENDIENTE','CAPTURA PENDIENTE\nCOBERTURA INCOMPLETA'
 return 'VALIDA','CAPTURA VALIDA'
