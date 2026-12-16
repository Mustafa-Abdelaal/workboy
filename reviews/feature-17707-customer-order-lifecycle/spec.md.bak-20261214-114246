Here's the story: https://dev.azure.com/milesegyptdt/RX/_sprints/backlog/RX%20Team/RX/Sprint%2063?workitem=17707
It's basically about adding action triggers to update landlord order request after it's been created. First we add new status for tenant invoice like rejected and cancelled. rejected is when a pharmacy gets the order (as a draft invoice) but they can choose to approve and prepare it (confirming the invoice/publishing draft) or refuse to prepare it and cancel it (rejected).
Then before the order is paid and finalized, customer or pharmacy or landlord can cancel it so we also separate those by different enums.
So now I have the additional flow of pharmacy rejecting draft invoice. the customer cancelling the order. both ofc updating tenant invoice as well as landlord order request. order being completed normally with also updating landlord order request on top of the normal flow to make sure it's completed.
Make sure also our normal POS/invoices flow still all work correctly
