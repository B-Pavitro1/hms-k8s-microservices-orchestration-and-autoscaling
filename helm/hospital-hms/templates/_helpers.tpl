{{- define "hospital-hms.name" -}}
hospital-hms
{{- end -}}

{{- define "hospital-hms.labels" -}}
app.kubernetes.io/name: {{ include "hospital-hms.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/part-of: hospital-hms
environment: {{ .Values.global.environment }}
{{- end -}}
