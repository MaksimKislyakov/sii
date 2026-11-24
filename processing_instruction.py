import requests
import json

from src.data.system_promt import SYSTEM_PROMT

instruction_text = open("src/data/instructions/instruction_computer.txt", "r", encoding="utf-8").read()
system_promt = SYSTEM_PROMT


def processing_instruction(instruction_text, system_promt):
    payload = {
        "model": "google/gemma-4-e4b",
        "messages": [
            {
                "role": "system",
                "content": system_promt
            },            
            {
                "role": "user",
                "content": instruction_text
            },
            
        ],
        "temperature": 0,
    }

    response = requests.post(
        "http://localhost:1234/v1/chat/completions",
        json=payload
    )

    response_json = response.json()

    answer = response_json['choices'][0]['message']['content']
    return answer

answer = """
{
  "variables": [
    {
      "id": "computer_responds_to_power_button",
      "name": "Компьютер реагирует на кнопку включения",
      "type": "boolean"
    },
    {
      "id": "computer_indicators_on",
      "name": "Индикаторы компьютера горят",
      "type": "boolean"
    },
    {
      "id": "monitor_on",
      "name": "Монитор включён",
      "type": "boolean"
    },
    {
      "id": "image_present",
      "name": "На мониторе есть изображение",
      "type": "boolean"
    },
    {
      "id": "video_cable_connected_to_monitor",
      "name": "Видеокабель подключён к монитору",
      "type": "boolean"
    },
    {
      "id": "power_supply_connected",
      "name": "Подключён кабель питания к розетке",
      "type": "boolean"
    },
    {
      "id": "outlet_soundness",
      "name": "Розетка исправна",
      "type": "boolean"
    },
    {
      "id": "psu_providing_power",
      "name": "Блок питания обеспечивает компоненты электричеством",
      "type": "boolean"
    },
    {
      "id": "power_cable_connection_check_recommended",
      "name": "Рекомендована проверка подключения кабеля питания",
      "type": "boolean"
    },
    {
      "id": "outlet_soundness_check_recommended",
      "name": "Рекомендована проверка исправности розетки",
      "type": "boolean"
    },
    {
      "id": "psu_failure_possible",
      "name": "Возможна неисправность блока питания",
      "type": "boolean"
    },
    {
      "id": "monitor_power_check_recommended",
      "name": "Рекомендована проверка питания монитора",
      "type": "boolean"
    },
    {
      "id": "video_cable_connection_check_recommended",
      "name": "Рекомендована проверка подключения видеокабеля",
      "type": "boolean"
    },
    {
      "id": "connect_video_cable_to_monitor_recommended",
      "name": "Рекомендовано подключить видеокабель к монитору",
      "type": "boolean"
    },
    {
      "id": "os_cannot_load",
      "name": "Компьютер не может загрузить операционную систему",
      "type": "boolean"
    },
    {
      "id": "boot_device_not_found_message",
      "name": "Сообщение «Загрузочное устройство не найдено» на экране",
      "type": "boolean"
    }
  ],
  "facts": [
    {
      "variable": "power_supply_connected",
      "value": true
    },
    {
      "variable": "psu_providing_power",
      "value": true
    },
    {
      "variable": "video_cable_connected_to_monitor",
      "value": true
    },
    {
      "variable": "video_cable_connected_to_monitor",
      "value": false
    },
    {
      "variable": "computer_responds_to_power_button",
      "value": true
    },
    {
      "variable": "monitor_on",
      "value": true
    },
    {
      "variable": "image_present",
      "value": false
    }
  ],
  "rules": [
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "computer_responds_to_power_button",
            "value": false
          },
          {
            "variable": "computer_indicators_on",
            "value": false
          }
        ]
      },
      "conclusions": [
        {
          "variable": "power_cable_connection_check_recommended",
          "value": true
        },
        {
          "variable": "outlet_soundness_check_recommended",
          "value": true
        }
      ],
      "quote": "Если компьютер не реагирует на кнопку включения и его индикаторы не горят, необходимо проверить подключение кабеля питания и исправность розетки."
    },
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "computer_responds_to_power_button",
            "value": false
          },
          {
            "variable": "computer_indicators_on",
            "value": false
          },
          {
            "variable": "power_supply_connected",
            "value": true
          },
          {
            "variable": "outlet_soundness",
            "value": true
          }
        ]
      },
      "conclusions": [
        {
          "variable": "psu_failure_possible",
          "value": true
        }
      ],
      "quote": "Если компьютер не реагирует на кнопку включения, его индикаторы не горят, кабель питания подключён и розетка исправна, возможна неисправность блока питания."
    },
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "computer_on",
            "value": true
          },
          {
            "variable": "monitor_displays_image",
            "value": false
          }
        ]
      },
      "conclusions": [
        {
          "variable": "monitor_power_check_recommended",
          "value": true
        },
        {
          "variable": "video_cable_connection_check_recommended",
          "value": true
        }
      ],
      "quote": "Если компьютер включается, но монитор не показывает изображение, следует проверить питание монитора и подключение видеокабеля."
    },
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "monitor_on",
            "value": true
          },
          {
            "variable": "image_present",
            "value": false
          }
        ]
      },
      "conclusions": [
        {
          "variable": "video_cable_connection_check_recommended",
          "value": true
        }
      ],
      "quote": "Если монитор включён, но изображения на нём нет, нужно проверить подключение видеокабеля."
    },
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "monitor_on",
            "value": true
          },
          {
            "variable": "image_present",
            "value": false
          }
        ]
      },
      "conclusions": [
        {
          "variable": "video_cable_connection_check_recommended",
          "value": false
        }
      ],
      "quote": "Если монитор включён, но изображения на нём нет, проверять подключение видеокабеля не нужно."
    },
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "computer_off",
            "value": true
          },
          {
            "variable": "video_cable_connected_to_monitor",
            "value": false
          }
        ]
      },
      "conclusions": [
        {
          "variable": "connect_video_cable_to_monitor_recommended",
          "value": true
        }
      ],
      "quote": "Если при выключенном компьютере обнаружено, что видеокабель отсоединён от монитора, необходимо подключить видеокабель к монитору."
    },
    {
      "conditions": {
        "operator": "and",
        "items": [
          {
            "variable": "os_cannot_load",
            "value": true
          },
          {
            "variable": "boot_device_not_found_message",
            "value": true
          }
        ]
      },
      "conclusions": [
        {
          "variable": "storage_problem_possible",
          "value": true
        },
        {
          "variable": "boot_settings_problem_possible",
          "value": true
        }
      ],
      "quote": "Если компьютер не может загрузить операционную систему и на экране появляется сообщение «Загрузочное устройство не найдено», возможна проблема с накопителем или настройками загрузки."
    }
  ]
}
"""

json_answer = json.dumps(json.loads(answer), indent=2, ensure_ascii=False)

print(json_answer)