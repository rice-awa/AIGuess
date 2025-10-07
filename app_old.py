from flask import Flask, request, render_template, jsonify, Response, redirect, url_for, send_file
import asyncio
import json
import os
import uuid
import datetime
from threading import Thread
from queue import Queue
from main import handler_letter_correct, handler_letter_correct_async, log_llm_response, handler_letter_correct_stream
from logger import setup_logger


app = Flask(__name__)


# 配置日志
logger = setup_logger(__name__)

# 任务队列与结果缓存
task_queue = Queue()
results_cache = {}
stream_results = {}  # 存储流式响应结果



if __name__ == "__main__":
    logger.info("启动应用服务器...")
    app.run(debug=True, port=8080, host='0.0.0.0')
