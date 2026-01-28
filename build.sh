echo "This is build step"
op=`helm lint greetings-chart`
if [[ $op =~ "WARNING" ]]; then
   echo "FAILED"
else
   echo "SUCCESS"
fi