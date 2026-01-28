#!/bin/bash

echo "This is deploy step"

Namespace=ns32986

kubectl create namespace $Namespace || echo "Namespace already exists."
helm upgrade --install greetings greetings-chart -n $Namespace
kubectl get pods -n $Namespace
kubectl get pods -A