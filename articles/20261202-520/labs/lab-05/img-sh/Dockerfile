FROM nginx:alpine
COPY app /app
# 关键：nginx 官方镜像默认 STOPSIGNAL 是 SIGQUIT，会干扰 SIGTERM 实验
STOPSIGNAL SIGTERM
