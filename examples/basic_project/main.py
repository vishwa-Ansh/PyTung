import json from "json"
import { Trainer, CNN as ConvNet } from "@/training/train"

trainer = Trainer()
model = ConvNet()
trainer.train()
model.forward()
print(json.dumps({"status": "complete"}))
